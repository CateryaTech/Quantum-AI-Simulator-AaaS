// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/Counters.sol";

/**
 * @title EthicalAICertificate
 * @dev NFT certificates for ethical AI audits - Quantum-Ethical AI AaaS
 * @author Ary HH, CATERYA Tech
 * 
 * Deployed on: Ethereum Mainnet / Polygon / Sepolia (testnet)
 * Standard: ERC-721 with on-chain audit hash anchoring
 */
contract EthicalAICertificate is ERC721URIStorage, Ownable {
    using Counters for Counters.Counter;
    Counters.Counter private _tokenIds;

    // Certificate data structure
    struct Certificate {
        bytes32 auditHash;      // SHA-256 hash of audit report
        uint256 overallScore;   // Score 0-100
        string sector;          // finance/healthcare/defi
        string riskLevel;       // MINIMAL/LOW/MEDIUM/HIGH/CRITICAL
        bool euAiActCompliant;  // EU AI Act compliance
        bool gdprCompliant;     // GDPR compliance
        address issuer;         // Issuing address
        uint256 issuedAt;       // Block timestamp
    }

    // tokenId => Certificate
    mapping(uint256 => Certificate) public certificates;
    // auditHash => tokenId (prevent duplicate certs)
    mapping(bytes32 => uint256) public auditHashToToken;

    // Fee configuration
    uint256 public mintFee = 0.01 ether;     // 0.01 ETH per certificate
    address public feeRecipient;

    // Events
    event CertificateMinted(
        address indexed to,
        uint256 indexed tokenId,
        bytes32 auditHash,
        uint256 score,
        string sector
    );

    event CertificateVerified(
        uint256 indexed tokenId,
        bytes32 auditHash,
        bool valid
    );

    constructor(address _feeRecipient) ERC721("Ethical AI Certificate", "EAIC") Ownable(msg.sender) {
        feeRecipient = _feeRecipient;
    }

    /**
     * @dev Mint an ethical AI certificate (owner only - called by backend)
     * @param to Recipient address
     * @param tokenURI IPFS URI for NFT metadata
     * @param auditHash SHA-256 hash of audit report
     * @param overallScore Audit score 0-100
     * @param sector Industry sector
     * @param riskLevel Risk classification
     * @param euCompliant EU AI Act compliance status
     * @param gdprCompliant GDPR compliance status
     */
    function mintCertificate(
        address to,
        string memory tokenURI,
        bytes32 auditHash,
        uint256 overallScore,
        string memory sector,
        string memory riskLevel,
        bool euCompliant,
        bool gdprCompliant
    ) external onlyOwner returns (uint256) {
        require(auditHashToToken[auditHash] == 0, "Certificate already exists for this audit");
        require(overallScore <= 100, "Score must be 0-100");

        _tokenIds.increment();
        uint256 newTokenId = _tokenIds.current();

        _safeMint(to, newTokenId);
        _setTokenURI(newTokenId, tokenURI);

        certificates[newTokenId] = Certificate({
            auditHash: auditHash,
            overallScore: overallScore,
            sector: sector,
            riskLevel: riskLevel,
            euAiActCompliant: euCompliant,
            gdprCompliant: gdprCompliant,
            issuer: msg.sender,
            issuedAt: block.timestamp
        });

        auditHashToToken[auditHash] = newTokenId;

        emit CertificateMinted(to, newTokenId, auditHash, overallScore, sector);
        return newTokenId;
    }

    /**
     * @dev Self-mint (user pays fee) - for direct on-chain requests
     */
    function selfMint(
        string memory tokenURI,
        bytes32 auditHash,
        uint256 overallScore,
        string memory sector
    ) external payable returns (uint256) {
        require(msg.value >= mintFee, "Insufficient fee");
        require(auditHashToToken[auditHash] == 0, "Certificate already exists");

        _tokenIds.increment();
        uint256 newTokenId = _tokenIds.current();

        _safeMint(msg.sender, newTokenId);
        _setTokenURI(newTokenId, tokenURI);

        certificates[newTokenId] = Certificate({
            auditHash: auditHash,
            overallScore: overallScore,
            sector: sector,
            riskLevel: overallScore >= 80 ? "LOW" : overallScore >= 60 ? "MEDIUM" : "HIGH",
            euAiActCompliant: overallScore >= 70,
            gdprCompliant: overallScore >= 65,
            issuer: msg.sender,
            issuedAt: block.timestamp
        });

        auditHashToToken[auditHash] = newTokenId;

        // Transfer fee to recipient
        (bool sent, ) = feeRecipient.call{value: msg.value}("");
        require(sent, "Fee transfer failed");

        emit CertificateMinted(msg.sender, newTokenId, auditHash, overallScore, sector);
        return newTokenId;
    }

    /**
     * @dev Verify a certificate's audit hash matches
     */
    function verifyCertificate(uint256 tokenId, bytes32 expectedHash) external returns (bool) {
        require(_ownerOf(tokenId) != address(0), "Token does not exist");
        bool valid = certificates[tokenId].auditHash == expectedHash;
        emit CertificateVerified(tokenId, expectedHash, valid);
        return valid;
    }

    /**
     * @dev Get full certificate data
     */
    function getCertificate(uint256 tokenId) external view returns (Certificate memory) {
        require(_ownerOf(tokenId) != address(0), "Token does not exist");
        return certificates[tokenId];
    }

    /**
     * @dev Get certificate hash (compatibility function)
     */
    function getCertificateHash(uint256 tokenId) external view returns (bytes32) {
        return certificates[tokenId].auditHash;
    }

    /**
     * @dev Total certificates issued
     */
    function totalCertificates() external view returns (uint256) {
        return _tokenIds.current();
    }

    // Admin functions
    function setMintFee(uint256 _fee) external onlyOwner {
        mintFee = _fee;
    }

    function setFeeRecipient(address _recipient) external onlyOwner {
        feeRecipient = _recipient;
    }

    function withdraw() external onlyOwner {
        (bool sent, ) = owner().call{value: address(this).balance}("");
        require(sent, "Withdrawal failed");
    }
}
