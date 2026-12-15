package pl.pw.agentbench;

import jadex.bridge.IComponentIdentifier;
import jadex.bridge.IInternalAccess;
import jadex.bridge.component.IExecutionFeature;
import jadex.bridge.component.IMessageFeature;
import jadex.bridge.fipa.FipaMessage;
import jadex.micro.annotation.Agent;
import jadex.micro.annotation.OnMessage;
import jadex.micro.annotation.OnStart;

import java.security.SecureRandom;
import java.util.List;
import java.util.Random;
import java.util.UUID;

/**
 * Common lifecycle, messaging, and repetition control for benchmark agents.
 */
public abstract class BaseBenchmarkAgent {
    @Agent
    protected IInternalAccess agent;

    protected Random random;
    protected int index;
    protected int repetitionsRemaining;
    protected final SecureRandom secureRandom = new SecureRandom();

    /**
     * Registers the worker and initializes its deterministic benchmark state.
     */
    @OnStart
    public void onStart() {
        this.index = AgentDirectory.registerWorker(agent.getId());
        this.repetitionsRemaining = BenchmarkConfig.repetitionsNum;
        this.random = new Random(BenchmarkConfig.seed + (long) index * 9973L);
        LogUtil.logInitMessage("running", agent.getId().getName());
    }

    /**
     * Routes the initialization inform or a protocol message to the subclass.
     *
     * @param msg received FIPA message
     */
    @OnMessage
    public void onMessage(FipaMessage msg) {
        LogUtil.logMessage(msg, "R");

        if ("Start".equals(msg.getContent())) {
            handleInitSignal();
            return;
        }

        handleProtocolMessage(msg);
    }

    protected void handleInitSignal() {
        if (repetitionsRemaining > 0) {
            repetitionsRemaining--;
            startFirstRound();
        } else {
            stopAgent();
        }
    }

    /** Starts the first round after the initialization signal. */
    protected abstract void startFirstRound();

    /** Handles a message belonging to the configured benchmark protocol. */
    protected abstract void handleProtocolMessage(FipaMessage msg);

    /** Logs and sends a FIPA message to the given receivers. */
    protected void send(FipaMessage msg, IComponentIdentifier... receivers) {
        LogUtil.logMessage(msg, "S");
        agent.getFeature(IMessageFeature.class).sendMessage(msg, receivers);
    }

    /** Builds a deterministic random payload using the benchmark configuration. */
    protected String randomPayload() {
        final String alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
        StringBuilder sb = new StringBuilder(BenchmarkConfig.contentSize);
        for (int i = 0; i < BenchmarkConfig.contentSize; i++) {
            sb.append(alphabet.charAt(random.nextInt(alphabet.length())));
        }
        return sb.toString();
    }

    /** Creates a unique value for a message's reply identifier. */
    protected String replyWith() {
        return "rw-" + UUID.randomUUID();
    }

    /** Creates a unique conversation identifier. */
    protected String conversationId() {
        return "cid-" + UUID.randomUUID();
    }

    /** Unregisters and terminates this worker. */
    protected void stopAgent() {
        LogUtil.logInfoMessage("Stopping agent", agent.getId().getName());
        AgentDirectory.unregisterWorker(index);
        agent.killComponent();
    }

    /**
     * Runs another protocol step while repetitions remain, otherwise stops.
     */
    protected void continueOrStop(Runnable nextStep) {
        if (repetitionsRemaining > 0) {
            repetitionsRemaining--;
            nextStep.run();
        } else {
            stopAgent();
        }
    }

    protected void shortDelay(long millis) {
        agent.getFeature(IExecutionFeature.class).waitForDelay(millis).get();
    }

    protected List<IComponentIdentifier> peers() {
        return AgentDirectory.getPeers(index);
    }
}
