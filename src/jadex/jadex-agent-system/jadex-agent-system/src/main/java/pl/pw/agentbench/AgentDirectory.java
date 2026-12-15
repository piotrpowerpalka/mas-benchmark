package pl.pw.agentbench;

import jadex.bridge.IComponentIdentifier;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ThreadLocalRandom;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.Collectors;

/**
 * Thread-safe agent directory shared by all benchmark workers.
 */
public final class AgentDirectory {
    private static final AtomicInteger NEXT_INDEX = new AtomicInteger(0);
    private static final Map<Integer, IComponentIdentifier> AGENTS = new ConcurrentHashMap<>();
    private static final AtomicInteger ACTIVE_WORKERS = new AtomicInteger(0);

    private AgentDirectory() {
    }

    /**
     * Registers a worker and returns its stable directory index.
     *
     * @param id component identifier of the worker
     * @return index assigned to the worker
     */
    public static int registerWorker(IComponentIdentifier id) {
        int index = NEXT_INDEX.getAndIncrement();
        AGENTS.put(index, id);
        ACTIVE_WORKERS.incrementAndGet();
        return index;
    }

    /**
     * Removes a worker and ends the benchmark when no active workers remain.
     *
     * @param index directory index returned during registration
     */
    public static void unregisterWorker(int index) {
        AGENTS.remove(index);
        int left = ACTIVE_WORKERS.decrementAndGet();
        if (left <= 0) {
            System.exit(0);
        }
    }

    public static int countWorkers() {
        return AGENTS.size();
    }

    /**
     * Returns all registered workers other than the caller in index order.
     *
     * @param selfIndex caller's directory index
     * @return peers available for benchmark messages
     */
    public static List<IComponentIdentifier> getPeers(int selfIndex) {
        return AGENTS.entrySet().stream()
                .filter(e -> e.getKey() != selfIndex)
                .sorted(Map.Entry.comparingByKey())
                .map(Map.Entry::getValue)
                .collect(Collectors.toList());
    }

    /**
     * Selects a random peer from the agent directory.
     *
     * @param selfIndex caller's directory index
     * @return selected peer, or {@code null} when none exists
     */
    public static IComponentIdentifier randomPeer(int selfIndex) {
        List<IComponentIdentifier> peers = getPeers(selfIndex);
        if (peers.isEmpty()) {
            return null;
        }
        return peers.get(ThreadLocalRandom.current().nextInt(peers.size()));
    }

    /**
     * Selects up to {@code groupSize} shuffled peers.
     *
     * @param selfIndex caller's directory index
     * @param groupSize maximum number of peers to return
     * @return selected peers, possibly fewer than requested
     */
    public static List<IComponentIdentifier> randomGroup(int selfIndex, int groupSize) {
        List<IComponentIdentifier> peers = new ArrayList<>(getPeers(selfIndex));
        if (peers.isEmpty()) {
            return Collections.emptyList();
        }
        Collections.shuffle(peers);
        return peers.subList(0, Math.min(groupSize, peers.size()));
    }

    /** Returns all registered workers in directory-index order. */
    public static List<IComponentIdentifier> allWorkers() {
        return AGENTS.entrySet().stream()
                .sorted(Map.Entry.comparingByKey())
                .map(Map.Entry::getValue)
                .collect(Collectors.toList());
    }
}
