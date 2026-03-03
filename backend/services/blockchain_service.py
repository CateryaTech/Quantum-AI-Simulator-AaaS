"""
Blockchain Certificate Service
Mints NFT Ethical Certificates on Ethereum using Web3.py
"""

import json
import hashlib
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass

logger = logging.getLogger(__name__)

try:
    from web3 import Web3
    from web3.middleware import geth_poa_middleware
    from eth_account import Account
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False
    logger.warning("Web3.py not available - blockchain features in mock mode")

from backend.core.config import settings


# Minimal ERC-721 ABI for minting
ETHICAL_CERT_ABI = [
    {
        "inputs": [
            {"name": "to", "type": "address"},
            {"name": "tokenURI", "type": "string"},
            {"name": "auditHash", "type": "bytes32"},
        ],
        "name": "mintCertificate",
        "outputs": [{"name": "tokenId", "type": "uint256"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "tokenId", "type": "uint256"}],
        "name": "getCertificateHash",
        "outputs": [{"name": "", "type": "bytes32"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "to", "type": "address"},
            {"indexed": True, "name": "tokenId", "type": "uint256"},
            {"indexed": False, "name": "auditHash", "type": "bytes32"},
        ],
        "name": "CertificateMinted",
        "type": "event"
    }
]


@dataclass
class CertificateMetadata:
    audit_id: str
    simulation_id: str
    overall_score: float
    risk_level: str
    sector: str
    eu_ai_act_compliant: bool
    gdpr_compliant: bool
    issuer: str = "CATERYA Tech - Quantum-Ethical AI AaaS"
    issued_at: str = ""

    def __post_init__(self):
        if not self.issued_at:
            self.issued_at = datetime.utcnow().isoformat()

    def to_nft_metadata(self) -> Dict:
        """Generate OpenSea-compatible NFT metadata"""
        score_color = (
            "gold" if self.overall_score >= 80 else
            "silver" if self.overall_score >= 60 else
            "bronze"
        )
        return {
            "name": f"Ethical AI Certificate #{self.audit_id[:8].upper()}",
            "description": (
                f"Verifiable Ethical AI Certificate issued by CATERYA Tech. "
                f"Sector: {self.sector.upper()} | Score: {self.overall_score}/100 | "
                f"Risk: {self.risk_level} | EU AI Act: {'✓' if self.eu_ai_act_compliant else '✗'}"
            ),
            "image": f"https://api.cateryatech.com/certificates/{self.audit_id}/badge.png",
            "external_url": f"https://app.cateryatech.com/certificates/{self.audit_id}",
            "attributes": [
                {"trait_type": "Sector", "value": self.sector.capitalize()},
                {"trait_type": "Overall Score", "value": self.overall_score, "max_value": 100},
                {"trait_type": "Risk Level", "value": self.risk_level},
                {"trait_type": "EU AI Act Compliant", "value": "Yes" if self.eu_ai_act_compliant else "No"},
                {"trait_type": "GDPR Compliant", "value": "Yes" if self.gdpr_compliant else "No"},
                {"trait_type": "Certificate Grade", "value": score_color.capitalize()},
                {"trait_type": "Issued Date", "value": self.issued_at[:10]},
                {"trait_type": "Issuer", "value": self.issuer},
            ],
            "certificate_data": {
                "audit_id": self.audit_id,
                "simulation_id": self.simulation_id,
                "issuer": self.issuer,
                "issued_at": self.issued_at,
            }
        }


class BlockchainService:
    """Ethereum NFT certificate minting service"""

    def __init__(self):
        self.web3 = None
        self.contract = None
        self.available = WEB3_AVAILABLE

        if WEB3_AVAILABLE:
            self._init_web3()

    def _init_web3(self):
        try:
            self.web3 = Web3(Web3.HTTPProvider(settings.WEB3_PROVIDER_URL))
            if settings.CHAIN_ID in [80001, 137]:  # Polygon
                self.web3.middleware_onion.inject(geth_poa_middleware, layer=0)

            if settings.CONTRACT_ADDRESS and settings.CONTRACT_ADDRESS != "":
                self.contract = self.web3.eth.contract(
                    address=Web3.to_checksum_address(settings.CONTRACT_ADDRESS),
                    abi=ETHICAL_CERT_ABI
                )
            logger.info(f"Web3 connected: {self.web3.is_connected()}")
        except Exception as e:
            logger.error(f"Web3 init failed: {e}")
            self.available = False

    async def mint_certificate(
        self,
        audit_report: Dict[str, Any],
        recipient_address: str,
        ipfs_metadata_uri: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Mint NFT ethical certificate on Ethereum.
        Falls back to mock if Web3 unavailable.
        """
        meta = CertificateMetadata(
            audit_id=audit_report.get("audit_id", "unknown"),
            simulation_id=audit_report.get("simulation_id", "unknown"),
            overall_score=audit_report.get("overall_score", 0),
            risk_level=audit_report.get("risk_level", "UNKNOWN"),
            sector=audit_report.get("sector", "general"),
            eu_ai_act_compliant=audit_report.get("compliance", {}).get("eu_ai_act_compliant", False),
            gdpr_compliant=audit_report.get("compliance", {}).get("gdpr_compliant", False),
        )

        nft_metadata = meta.to_nft_metadata()
        audit_hash = bytes.fromhex(audit_report.get("audit_hash", "0" * 64))

        if not self.available or not self.contract:
            return self._mock_mint(meta, nft_metadata, ipfs_metadata_uri or f"ipfs://mock/{meta.audit_id}")

        try:
            # Build transaction
            account = Account.from_key(settings.PRIVATE_KEY)
            nonce = self.web3.eth.get_transaction_count(account.address)
            gas_price = self.web3.eth.gas_price

            token_uri = ipfs_metadata_uri or f"https://api.cateryatech.com/metadata/{meta.audit_id}"

            tx = self.contract.functions.mintCertificate(
                Web3.to_checksum_address(recipient_address),
                token_uri,
                audit_hash[:32]
            ).build_transaction({
                "chainId": settings.CHAIN_ID,
                "from": account.address,
                "nonce": nonce,
                "gasPrice": gas_price,
                "gas": 200000,
            })

            signed = account.sign_transaction(tx)
            tx_hash = self.web3.eth.send_raw_transaction(signed.rawTransaction)
            receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            # Parse token ID from event logs
            token_id = None
            if receipt.logs:
                try:
                    parsed = self.contract.events.CertificateMinted().process_receipt(receipt)
                    if parsed:
                        token_id = parsed[0]["args"]["tokenId"]
                except Exception:
                    token_id = int(tx_hash.hex()[:8], 16)  # fallback

            return {
                "success": True,
                "tx_hash": tx_hash.hex(),
                "token_id": token_id,
                "recipient": recipient_address,
                "metadata_uri": token_uri,
                "network": "ethereum" if settings.CHAIN_ID == 1 else "testnet",
                "block_number": receipt.blockNumber,
                "gas_used": receipt.gasUsed,
                "certificate": nft_metadata,
                "verify_url": f"https://etherscan.io/tx/{tx_hash.hex()}"
            }

        except Exception as e:
            logger.error(f"Blockchain mint failed: {e}")
            return {"success": False, "error": str(e), "mock": self._mock_mint(meta, nft_metadata, "")}

    def _mock_mint(self, meta: CertificateMetadata, nft_metadata: Dict, uri: str) -> Dict[str, Any]:
        """Mock certificate for demo/dev mode"""
        mock_hash = hashlib.sha256(meta.audit_id.encode()).hexdigest()
        return {
            "success": True,
            "mock": True,
            "tx_hash": f"0x{mock_hash}",
            "token_id": int(mock_hash[:8], 16),
            "recipient": settings.ETH_ADDRESS,
            "metadata_uri": uri or f"ipfs://QmDemo{meta.audit_id[:16]}",
            "network": "mock (deploy contract for production)",
            "certificate": nft_metadata,
            "verify_url": f"https://testnets.opensea.io/assets/sepolia/{settings.CONTRACT_ADDRESS or '0x...'}"
        }

    async def verify_certificate(self, tx_hash: str) -> Dict[str, Any]:
        """Verify a certificate on-chain"""
        if not self.available:
            return {"verified": True, "mock": True, "tx_hash": tx_hash}

        try:
            receipt = self.web3.eth.get_transaction_receipt(tx_hash)
            return {
                "verified": receipt is not None and receipt.status == 1,
                "tx_hash": tx_hash,
                "block_number": receipt.blockNumber if receipt else None,
                "confirmations": (self.web3.eth.block_number - receipt.blockNumber) if receipt else 0,
            }
        except Exception as e:
            return {"verified": False, "error": str(e)}


# Singleton
blockchain_service = BlockchainService()
