#!/usr/bin/env bash
###############################################################################
# ssl-setup.sh — Let's Encrypt SSL Certificate Setup & Auto-renewal
#
# Usage:
#   chmod +x ssl-setup.sh
#   ./ssl-setup.sh --domain quantum-ai-saas.com --email cateryatech@proton.me
#   ./ssl-setup.sh --domain quantum-ai-saas.com --email cateryatech@proton.me --staging
#
# Auto-renewal via cron: added automatically
#
# Author : Ary HH <cateryatech@proton.me>
###############################################################################

set -euo pipefail

# ─── Colours ──────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
log()  { echo -e "${BLUE}[INFO]${NC} $*"; }
ok()   { echo -e "${GREEN}[OK]${NC} $*"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $*"; }
fail() { echo -e "${RED}[FAIL]${NC} $*"; exit 1; }

# ─── Defaults ─────────────────────────────────────────────────────────────────
DOMAIN=""
EMAIL=""
STAGING=false
WEBROOT="/var/www/certbot"
NGINX_CONF_DIR="/etc/nginx/conf.d"
CERT_DIR="/etc/letsencrypt/live"
RENEWAL_HOOK="/etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh"

# ─── Parse args ───────────────────────────────────────────────────────────────
while [[ $# -gt 0 ]]; do
  case $1 in
    --domain)  DOMAIN="$2"; shift 2 ;;
    --email)   EMAIL="$2";  shift 2 ;;
    --staging) STAGING=true; shift ;;
    *)         fail "Unknown argument: $1" ;;
  esac
done

[[ -z "$DOMAIN" ]] && fail "--domain is required"
[[ -z "$EMAIL"  ]] && fail "--email is required"

DOMAINS=(
    "${DOMAIN}"
    "www.${DOMAIN}"
    "api.${DOMAIN}"
    "staging.${DOMAIN}"
)
DOMAIN_ARGS=$(printf " -d %s" "${DOMAINS[@]}")

# ─── Install certbot if not present ───────────────────────────────────────────
install_certbot() {
    if command -v certbot &>/dev/null; then
        ok "certbot already installed: $(certbot --version 2>&1)"
        return
    fi

    log "Installing certbot..."
    if command -v apt-get &>/dev/null; then
        apt-get update -qq
        apt-get install -y certbot python3-certbot-nginx
    elif command -v yum &>/dev/null; then
        yum install -y certbot python3-certbot-nginx
    elif command -v brew &>/dev/null; then
        brew install certbot
    else
        fail "Cannot detect package manager. Install certbot manually."
    fi
    ok "certbot installed"
}

# ─── Create webroot for ACME challenge ────────────────────────────────────────
setup_webroot() {
    log "Setting up ACME webroot at ${WEBROOT}..."
    mkdir -p "${WEBROOT}/.well-known/acme-challenge"
    chmod -R 755 "${WEBROOT}"
    ok "Webroot ready"
}

# ─── Obtain certificate ───────────────────────────────────────────────────────
obtain_cert() {
    log "Requesting certificate for: ${DOMAINS[*]}"

    STAGING_FLAG=""
    if $STAGING; then
        STAGING_FLAG="--staging"
        warn "Using Let's Encrypt STAGING — certificate will not be trusted by browsers"
    fi

    certbot certonly \
        --webroot \
        --webroot-path "${WEBROOT}" \
        --email "${EMAIL}" \
        --agree-tos \
        --non-interactive \
        --expand \
        --rsa-key-size 4096 \
        $STAGING_FLAG \
        $DOMAIN_ARGS

    ok "Certificate obtained: ${CERT_DIR}/${DOMAIN}/"
}

# ─── Link certs to NGINX path ─────────────────────────────────────────────────
link_certs() {
    log "Linking certificates to /etc/ssl/certs/..."
    mkdir -p /etc/ssl/certs /etc/ssl/private

    ln -sf "${CERT_DIR}/${DOMAIN}/fullchain.pem" /etc/ssl/certs/fullchain.pem
    ln -sf "${CERT_DIR}/${DOMAIN}/privkey.pem"   /etc/ssl/certs/privkey.pem
    ln -sf "${CERT_DIR}/${DOMAIN}/chain.pem"     /etc/ssl/certs/chain.pem

    chmod 644 /etc/ssl/certs/fullchain.pem
    chmod 600 /etc/ssl/certs/privkey.pem

    ok "Certificates linked"
}

# ─── Reload NGINX ─────────────────────────────────────────────────────────────
reload_nginx() {
    if command -v nginx &>/dev/null; then
        log "Testing NGINX config..."
        nginx -t && nginx -s reload && ok "NGINX reloaded" || warn "NGINX reload failed — check config"
    elif command -v docker &>/dev/null; then
        log "Reloading NGINX via Docker..."
        docker exec $(docker ps -qf "name=nginx") nginx -s reload 2>/dev/null && ok "NGINX reloaded" || warn "No NGINX container found"
    elif command -v kubectl &>/dev/null; then
        log "Triggering NGINX pod restart via kubectl..."
        kubectl rollout restart deploy/nginx -n quantum-ethical 2>/dev/null || warn "kubectl not configured"
    fi
}

# ─── Create renewal hook ──────────────────────────────────────────────────────
setup_renewal_hook() {
    log "Setting up renewal deploy hook..."
    mkdir -p "$(dirname ${RENEWAL_HOOK})"

    cat > "${RENEWAL_HOOK}" << 'HOOK'
#!/usr/bin/env bash
# Auto-run after each successful renewal
set -e
if command -v nginx &>/dev/null; then
    nginx -t && nginx -s reload
elif command -v docker &>/dev/null; then
    docker exec $(docker ps -qf "name=nginx") nginx -s reload 2>/dev/null || true
elif command -v kubectl &>/dev/null; then
    kubectl rollout restart deploy/nginx -n quantum-ethical 2>/dev/null || true
fi
HOOK
    chmod +x "${RENEWAL_HOOK}"
    ok "Renewal hook installed: ${RENEWAL_HOOK}"
}

# ─── Setup cron renewal ───────────────────────────────────────────────────────
setup_cron() {
    log "Setting up auto-renewal cron job..."
    CRON_CMD="0 3 * * * certbot renew --quiet --deploy-hook '${RENEWAL_HOOK}' >> /var/log/certbot-renew.log 2>&1"

    # Add to crontab if not present
    crontab -l 2>/dev/null | grep -qF "certbot renew" || {
        (crontab -l 2>/dev/null; echo "${CRON_CMD}") | crontab -
        ok "Cron job added: daily check at 03:00 UTC"
    }
    ok "Auto-renewal configured"
}

# ─── Kubernetes cert-manager setup ────────────────────────────────────────────
setup_cert_manager() {
    log "Installing cert-manager in Kubernetes cluster..."

    if ! command -v kubectl &>/dev/null; then
        warn "kubectl not found — skipping cert-manager setup"
        return
    fi

    # Install cert-manager
    kubectl apply -f https://github.com/cert-manager/cert-manager/releases/latest/download/cert-manager.yaml

    log "Waiting for cert-manager pods..."
    kubectl wait --namespace cert-manager \
        --for=condition=ready pod \
        --selector=app.kubernetes.io/instance=cert-manager \
        --timeout=120s

    ok "cert-manager installed in cluster"

    # Apply ClusterIssuers (already defined in full-stack.yaml)
    if [[ -f "./k8s/base/full-stack.yaml" ]]; then
        kubectl apply -f ./k8s/base/full-stack.yaml --selector=kind=ClusterIssuer
        ok "ClusterIssuers applied"
    fi
}

# ─── KEDA install ─────────────────────────────────────────────────────────────
setup_keda() {
    if ! command -v helm &>/dev/null; then
        warn "helm not found — skipping KEDA setup"
        return
    fi
    log "Installing KEDA for Celery worker auto-scaling..."
    helm repo add kedacore https://kedacore.github.io/charts
    helm repo update
    helm upgrade --install keda kedacore/keda \
        --namespace keda \
        --create-namespace \
        --wait
    ok "KEDA installed"
}

# ─── DNS check ────────────────────────────────────────────────────────────────
check_dns() {
    log "Checking DNS propagation for ${DOMAIN}..."
    for d in "${DOMAINS[@]}"; do
        if host "$d" &>/dev/null 2>&1; then
            ok "${d} resolves OK"
        else
            warn "${d} — DNS not yet propagated (may take up to 48h)"
        fi
    done
}

# ─── Verify cert ──────────────────────────────────────────────────────────────
verify_cert() {
    log "Verifying certificate..."
    if [[ -f "${CERT_DIR}/${DOMAIN}/fullchain.pem" ]]; then
        EXPIRY=$(openssl x509 -noout -enddate -in "${CERT_DIR}/${DOMAIN}/fullchain.pem" | cut -d= -f2)
        SANS=$(openssl x509 -noout -text -in "${CERT_DIR}/${DOMAIN}/fullchain.pem" | grep -A1 "Subject Alternative Name" | tail -1)
        ok "Certificate valid until: ${EXPIRY}"
        ok "SANs: ${SANS}"
    else
        warn "Certificate not found at ${CERT_DIR}/${DOMAIN}/"
    fi
}

# ─── Main ─────────────────────────────────────────────────────────────────────
main() {
    echo -e "${BLUE}"
    echo "╔══════════════════════════════════════════════════╗"
    echo "║  SSL Setup — Quantum-Ethical AI AaaS             ║"
    echo "║  Domain : ${DOMAIN}"
    echo "║  Email  : ${EMAIL}"
    echo "╚══════════════════════════════════════════════════╝"
    echo -e "${NC}"

    check_dns
    install_certbot
    setup_webroot
    obtain_cert
    link_certs
    setup_renewal_hook
    setup_cron
    reload_nginx
    verify_cert

    echo ""
    echo -e "${GREEN}╔══════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║  SSL setup complete!                              ║${NC}"
    echo -e "${GREEN}║  https://${DOMAIN} is ready               ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════╝${NC}"
    echo ""
    echo "Next steps:"
    echo "  1. Point DNS A records to your server/load balancer IP"
    echo "  2. If using Kubernetes: kubectl apply -f k8s/base/full-stack.yaml"
    echo "  3. Test renewal: certbot renew --dry-run"
    echo "  4. Check expiry: openssl s_client -connect ${DOMAIN}:443 | openssl x509 -noout -dates"
}

main "$@"
