// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title  QuantumEthicalDAO v2
 * @notice On-chain governance for Quantum-Ethical AI AaaS platform.
 *         Handles feature requests, parameter updates, compliance policy
 *         changes, and emergency interventions via token-weighted voting.
 *
 * @dev    v2 additions:
 *           - escalation_threshold parameter updates via governance
 *           - user_role management proposals
 *           - Pilot program activation votes
 *           - Multi-signature execution option (3-of-5 guardian override)
 *           - Emissions: EthicsAuditRequired, PilotActivated, EscalationUpdated
 *           - On-chain AIBOM component approval votes
 *
 * Deployments:
 *   Sepolia testnet : 0x0000000000000000000000000000000000000001 (placeholder)
 *   Base mainnet   : TBD
 *
 * Author : Ary HH, CATERYA Tech <cateryatech@proton.me>
 * GitHub : https://github.com/cateryatech
 */

import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

// ─── Interfaces ───────────────────────────────────────────────────────────────

interface IQEToken {
    function balanceOf(address account) external view returns (uint256);
    function totalSupply() external view returns (uint256);
}

// ═══════════════════════════════════════════════════════════════════════════════
//  Contract
// ═══════════════════════════════════════════════════════════════════════════════

contract QuantumEthicalDAO is Ownable, ReentrancyGuard {

    // ─── Constants ────────────────────────────────────────────────────────────

    uint256 public constant VERSION = 2;
    uint256 public constant MAX_DESCRIPTION_LEN = 2000;
    uint256 public constant GUARDIAN_COUNT = 5;
    uint256 public constant GUARDIAN_THRESHOLD = 3;   // 3-of-5 multisig

    // ─── State ────────────────────────────────────────────────────────────────

    IQEToken public governanceToken;

    uint256 public proposalCount;
    uint256 public quorumThreshold      = 1_000 * 1e18;   // 1000 QE tokens
    uint256 public votingDuration       = 7 days;
    uint256 public executionDelay       = 2 days;          // timelock
    uint256 public proposalThreshold    = 100 * 1e18;      // min tokens to propose

    // Platform parameters controllable via DAO
    uint256 public escalationThreshold  = 70;              // 0–100 basis points (÷100)
    uint256 public defaultEpsilonDP     = 50;              // ÷100 = 0.50
    uint256 public defaultBiasThreshold = 80;              // ÷100 = 0.80
    bool    public pilotProgramActive   = false;

    address[GUARDIAN_COUNT] public guardians;
    uint8   public guardianCount;

    // ─── Enums ────────────────────────────────────────────────────────────────

    enum ProposalState {
        Pending, Active, Canceled, Defeated,
        Succeeded, Queued, Expired, Executed
    }

    enum ProposalCategory {
        FeatureAddition,    // 0 — new platform capability
        ParameterUpdate,    // 1 — audit/sim default params
        FeeStructure,       // 2 — pricing changes
        ComplianceUpdate,   // 3 — regulatory compliance rules
        EthicsPolicy,       // 4 — platform-wide ethics policies
        Emergency,          // 5 — urgent security / safety action
        AIBOMApproval,      // 6 — approve new AI component (v2)
        PilotProgram,       // 7 — activate / modify pilot programs (v2)
        UserRolePolicy,     // 8 — governance over role-based access (v2)
        EscalationPolicy    // 9 — update escalation thresholds (v2)
    }

    enum VoteOption { Against, For, Abstain }

    // ─── Structs ──────────────────────────────────────────────────────────────

    struct Proposal {
        uint256 id;
        address proposer;
        ProposalCategory category;
        string  title;
        string  description;
        string  ipfsMetadata;
        bytes   calldata_;
        address target;
        uint256 forVotes;
        uint256 againstVotes;
        uint256 abstainVotes;
        uint256 startTime;
        uint256 endTime;
        uint256 executionTime;        // 0 until queued
        uint8   ethicsImpactScore;    // 0–100
        string  affectedSectors;
        bool    requiresAudit;
        bool    executed;
        bool    canceled;
    }

    struct AIBOMComponent {
        string  componentId;
        string  name;
        string  version;
        string  supplier;
        uint8   riskLevel;            // 0=Low, 1=Medium, 2=High
        bool    biasAudited;
        bool    privacyReviewed;
        bool    governanceApproved;
        uint256 approvedAt;
        address approvedBy;
    }

    struct GuardianAction {
        uint256 proposalId;
        uint8   sigCount;
        mapping(address => bool) signed;
    }

    // ─── Storage ──────────────────────────────────────────────────────────────

    mapping(uint256 => Proposal)        public proposals;
    mapping(uint256 => mapping(address => bool))    public hasVoted;
    mapping(uint256 => mapping(address => VoteOption)) public voteRecords;
    mapping(string  => AIBOMComponent)  public aibomRegistry;
    mapping(uint256 => GuardianAction)  public guardianActions;
    string[] public registeredComponents;

    // ─── Events ───────────────────────────────────────────────────────────────

    event ProposalCreated(
        uint256 indexed proposalId, address indexed proposer,
        ProposalCategory category, string title, uint256 endTime
    );
    event VoteCast(
        uint256 indexed proposalId, address indexed voter,
        VoteOption support, uint256 weight, string reason
    );
    event ProposalQueued(uint256 indexed proposalId, uint256 executionTime);
    event ProposalExecuted(uint256 indexed proposalId);
    event ProposalCanceled(uint256 indexed proposalId);
    event EthicsAuditRequired(uint256 indexed proposalId, uint8 ethicsScore);
    event PilotActivated(bool indexed active, address indexed triggeredBy);
    event EscalationUpdated(uint256 oldThreshold, uint256 newThreshold);
    event DefaultParameterUpdated(string parameter, uint256 oldVal, uint256 newVal);
    event AIBOMComponentRegistered(string indexed componentId, string name, uint8 risk);
    event AIBOMComponentApproved(string indexed componentId, address approvedBy);
    event GuardianAdded(address indexed guardian);
    event GuardianSigned(uint256 indexed proposalId, address indexed guardian, uint8 sigCount);

    // ─── Modifiers ────────────────────────────────────────────────────────────

    modifier onlyTokenHolder() {
        require(governanceToken.balanceOf(msg.sender) >= proposalThreshold,
            "QE: insufficient governance tokens");
        _;
    }

    modifier proposalExists(uint256 proposalId) {
        require(proposalId > 0 && proposalId <= proposalCount, "QE: proposal not found");
        _;
    }

    modifier onlyGuardian() {
        bool isGuardian = false;
        for (uint i = 0; i < guardianCount; i++) {
            if (guardians[i] == msg.sender) { isGuardian = true; break; }
        }
        require(isGuardian, "QE: not a guardian");
        _;
    }

    // ─── Constructor ──────────────────────────────────────────────────────────

    constructor(address _governanceToken) Ownable(msg.sender) {
        require(_governanceToken != address(0), "QE: zero address");
        governanceToken = IQEToken(_governanceToken);
        // Platform owner is first guardian
        guardians[0] = msg.sender;
        guardianCount = 1;
    }

    // ═══════════════════════════════════════════════════════════════════════════
    //  Proposal creation
    // ═══════════════════════════════════════════════════════════════════════════

    /**
     * @notice Create a governance proposal.
     * @param category         ProposalCategory enum value
     * @param title            Short title (< 100 chars)
     * @param description      Detailed description (< 2000 chars)
     * @param ipfsMetadata     CIDv1 pointing to full proposal JSON on IPFS
     * @param calldata_        ABI-encoded call for on-chain execution (optional)
     * @param target           Contract to call on execution (optional, zero if none)
     * @param ethicsImpactScore 0–100 self-declared ethics impact
     * @param affectedSectors  Comma-separated sector list
     */
    function createProposal(
        ProposalCategory category,
        string calldata title,
        string calldata description,
        string calldata ipfsMetadata,
        bytes  calldata calldata_,
        address target,
        uint8  ethicsImpactScore,
        string calldata affectedSectors
    ) external onlyTokenHolder returns (uint256) {
        require(bytes(title).length > 0 && bytes(title).length <= 100, "QE: bad title length");
        require(bytes(description).length <= MAX_DESCRIPTION_LEN, "QE: description too long");
        require(ethicsImpactScore <= 100, "QE: impact score out of range");

        proposalCount++;
        uint256 pid = proposalCount;

        Proposal storage p = proposals[pid];
        p.id                = pid;
        p.proposer          = msg.sender;
        p.category          = category;
        p.title             = title;
        p.description       = description;
        p.ipfsMetadata      = ipfsMetadata;
        p.calldata_         = calldata_;
        p.target            = target;
        p.startTime         = block.timestamp;
        p.endTime           = block.timestamp + votingDuration;
        p.ethicsImpactScore = ethicsImpactScore;
        p.affectedSectors   = affectedSectors;
        p.requiresAudit     = ethicsImpactScore >= 75;

        emit ProposalCreated(pid, msg.sender, category, title, p.endTime);
        if (p.requiresAudit) {
            emit EthicsAuditRequired(pid, ethicsImpactScore);
        }

        return pid;
    }

    // ═══════════════════════════════════════════════════════════════════════════
    //  Voting
    // ═══════════════════════════════════════════════════════════════════════════

    /**
     * @notice Cast a vote on an active proposal.
     * @param proposalId ID of the proposal
     * @param support    VoteOption: 0=Against, 1=For, 2=Abstain
     * @param reason     Optional on-chain reason string
     */
    function castVote(
        uint256 proposalId,
        VoteOption support,
        string calldata reason
    ) external proposalExists(proposalId) nonReentrant {
        Proposal storage p = proposals[proposalId];
        require(block.timestamp <= p.endTime, "QE: voting period ended");
        require(!p.canceled, "QE: proposal canceled");
        require(!hasVoted[proposalId][msg.sender], "QE: already voted");

        uint256 weight = governanceToken.balanceOf(msg.sender);
        require(weight > 0, "QE: zero voting weight");

        hasVoted[proposalId][msg.sender]    = true;
        voteRecords[proposalId][msg.sender] = support;

        if (support == VoteOption.For)          p.forVotes     += weight;
        else if (support == VoteOption.Against) p.againstVotes += weight;
        else                                    p.abstainVotes += weight;

        emit VoteCast(proposalId, msg.sender, support, weight, reason);
    }

    // ═══════════════════════════════════════════════════════════════════════════
    //  Proposal lifecycle
    // ═══════════════════════════════════════════════════════════════════════════

    function queueProposal(uint256 proposalId) external proposalExists(proposalId) {
        require(getProposalState(proposalId) == ProposalState.Succeeded, "QE: not succeeded");
        Proposal storage p = proposals[proposalId];
        p.executionTime = block.timestamp + executionDelay;
        emit ProposalQueued(proposalId, p.executionTime);
    }

    function executeProposal(uint256 proposalId) external proposalExists(proposalId) nonReentrant {
        require(getProposalState(proposalId) == ProposalState.Queued, "QE: not queued");
        Proposal storage p = proposals[proposalId];
        require(block.timestamp >= p.executionTime, "QE: timelock active");

        p.executed = true;

        // Execute on-chain call if provided
        if (p.target != address(0) && p.calldata_.length > 0) {
            (bool ok, ) = p.target.call(p.calldata_);
            require(ok, "QE: execution failed");
        }

        // Auto-apply v2 parameter updates
        _applyParameterUpdate(p);

        emit ProposalExecuted(proposalId);
    }

    function cancelProposal(uint256 proposalId) external proposalExists(proposalId) {
        Proposal storage p = proposals[proposalId];
        require(msg.sender == p.proposer || msg.sender == owner(), "QE: unauthorized cancel");
        require(!p.executed, "QE: already executed");
        p.canceled = true;
        emit ProposalCanceled(proposalId);
    }

    // ─── Auto-apply recognized parameter updates ──────────────────────────────

    function _applyParameterUpdate(Proposal storage p) internal {
        if (p.category == ProposalCategory.EscalationPolicy) {
            // Decode new threshold from calldata[0:32]
            if (p.calldata_.length >= 32) {
                uint256 newThreshold;
                assembly { newThreshold := calldataload(p.calldata_.offset) }
                if (newThreshold > 0 && newThreshold <= 100) {
                    emit EscalationUpdated(escalationThreshold, newThreshold);
                    escalationThreshold = newThreshold;
                }
            }
        } else if (p.category == ProposalCategory.PilotProgram) {
            pilotProgramActive = !pilotProgramActive;
            emit PilotActivated(pilotProgramActive, msg.sender);
        } else if (p.category == ProposalCategory.ParameterUpdate) {
            // Generic event — off-chain backend reads and applies
            emit DefaultParameterUpdated("generic", 0, 0);
        }
    }

    // ═══════════════════════════════════════════════════════════════════════════
    //  AIBOM Registry (v2)
    // ═══════════════════════════════════════════════════════════════════════════

    function registerAIBOMComponent(
        string calldata componentId,
        string calldata name,
        string calldata version_,
        string calldata supplier,
        uint8  riskLevel,
        bool   biasAudited,
        bool   privacyReviewed
    ) external onlyOwner {
        require(riskLevel <= 2, "QE: invalid risk level");
        aibomRegistry[componentId] = AIBOMComponent({
            componentId: componentId, name: name, version: version_,
            supplier: supplier, riskLevel: riskLevel,
            biasAudited: biasAudited, privacyReviewed: privacyReviewed,
            governanceApproved: false, approvedAt: 0, approvedBy: address(0),
        });
        registeredComponents.push(componentId);
        emit AIBOMComponentRegistered(componentId, name, riskLevel);
    }

    function approveAIBOMComponent(string calldata componentId) external {
        // Requires governance approval (caller must be DAO executor or owner)
        require(msg.sender == owner() || msg.sender == address(this), "QE: unauthorized");
        AIBOMComponent storage c = aibomRegistry[componentId];
        require(bytes(c.componentId).length > 0, "QE: component not found");
        c.governanceApproved = true;
        c.approvedAt         = block.timestamp;
        c.approvedBy         = msg.sender;
        emit AIBOMComponentApproved(componentId, msg.sender);
    }

    // ═══════════════════════════════════════════════════════════════════════════
    //  Guardian multi-sig (emergency override)
    // ═══════════════════════════════════════════════════════════════════════════

    function addGuardian(address guardian) external onlyOwner {
        require(guardianCount < GUARDIAN_COUNT, "QE: max guardians");
        for (uint i = 0; i < guardianCount; i++) {
            require(guardians[i] != guardian, "QE: already guardian");
        }
        guardians[guardianCount++] = guardian;
        emit GuardianAdded(guardian);
    }

    /**
     * @notice Emergency guardian sign-off for a proposal.
     *         When GUARDIAN_THRESHOLD guardians have signed, proposal is fast-tracked.
     */
    function guardianSign(uint256 proposalId) external onlyGuardian proposalExists(proposalId) {
        GuardianAction storage ga = guardianActions[proposalId];
        require(!ga.signed[msg.sender], "QE: guardian already signed");
        ga.proposalId = proposalId;
        ga.signed[msg.sender] = true;
        ga.sigCount++;
        emit GuardianSigned(proposalId, msg.sender, ga.sigCount);
    }

    function getGuardianSignCount(uint256 proposalId) external view returns (uint8) {
        return guardianActions[proposalId].sigCount;
    }

    // ═══════════════════════════════════════════════════════════════════════════
    //  Views
    // ═══════════════════════════════════════════════════════════════════════════

    function getProposalState(uint256 proposalId) public view
        proposalExists(proposalId) returns (ProposalState)
    {
        Proposal storage p = proposals[proposalId];
        if (p.canceled) return ProposalState.Canceled;
        if (p.executed) return ProposalState.Executed;
        if (block.timestamp < p.startTime) return ProposalState.Pending;
        if (block.timestamp <= p.endTime) return ProposalState.Active;

        uint256 total = p.forVotes + p.againstVotes + p.abstainVotes;
        if (total < quorumThreshold) return ProposalState.Defeated;
        if (p.forVotes <= p.againstVotes) return ProposalState.Defeated;

        if (p.executionTime == 0) return ProposalState.Succeeded;
        if (block.timestamp < p.executionTime) return ProposalState.Queued;
        if (block.timestamp > p.executionTime + 14 days) return ProposalState.Expired;
        return ProposalState.Queued;
    }

    function getProposalVotes(uint256 proposalId) external view
        proposalExists(proposalId)
        returns (uint256 forVotes, uint256 againstVotes, uint256 abstainVotes)
    {
        Proposal storage p = proposals[proposalId];
        return (p.forVotes, p.againstVotes, p.abstainVotes);
    }

    function hasReachedQuorum(uint256 proposalId) external view
        proposalExists(proposalId) returns (bool)
    {
        Proposal storage p = proposals[proposalId];
        return (p.forVotes + p.againstVotes + p.abstainVotes) >= quorumThreshold;
    }

    function getRegisteredComponents() external view returns (string[] memory) {
        return registeredComponents;
    }

    function getPlatformParams() external view returns (
        uint256 escalation, uint256 epsilonDP, uint256 biasThreshold, bool pilotActive
    ) {
        return (escalationThreshold, defaultEpsilonDP, defaultBiasThreshold, pilotProgramActive);
    }

    // ═══════════════════════════════════════════════════════════════════════════
    //  Admin parameter setters (owner only, or via DAO execution)
    // ═══════════════════════════════════════════════════════════════════════════

    function setQuorumThreshold(uint256 newQuorum) external onlyOwner {
        require(newQuorum > 0, "QE: zero quorum");
        quorumThreshold = newQuorum;
    }

    function setVotingDuration(uint256 duration) external onlyOwner {
        require(duration >= 1 days && duration <= 30 days, "QE: bad duration");
        votingDuration = duration;
    }

    function setExecutionDelay(uint256 delay) external onlyOwner {
        require(delay >= 1 hours && delay <= 7 days, "QE: bad delay");
        executionDelay = delay;
    }

    function setEscalationThreshold(uint256 newThreshold) external {
        require(msg.sender == owner() || msg.sender == address(this), "QE: unauthorized");
        require(newThreshold > 0 && newThreshold <= 100, "QE: out of range");
        emit EscalationUpdated(escalationThreshold, newThreshold);
        escalationThreshold = newThreshold;
    }

    function setDefaultEpsilonDP(uint256 newEpsilon) external {
        require(msg.sender == owner() || msg.sender == address(this), "QE: unauthorized");
        require(newEpsilon >= 1 && newEpsilon <= 1000, "QE: out of range");
        emit DefaultParameterUpdated("epsilon_dp", defaultEpsilonDP, newEpsilon);
        defaultEpsilonDP = newEpsilon;
    }

    function activatePilotProgram(bool active) external {
        require(msg.sender == owner() || msg.sender == address(this), "QE: unauthorized");
        pilotProgramActive = active;
        emit PilotActivated(active, msg.sender);
    }
}
