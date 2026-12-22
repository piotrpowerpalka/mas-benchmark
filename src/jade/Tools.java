


import jade.core.AID;
import jade.lang.acl.ACLMessage;

import java.time.OffsetDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Random;

/**
 * Shared payload, timestamp, and benchmark logging utilities.
 */
public final class Tools {
    private Tools() {}

    private static final char[] ALNUM = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".toCharArray();
    //private static final DateTimeFormatter TS = DateTimeFormatter.ISO_OFFSET_DATE_TIME;
    private static final DateTimeFormatter TS = DateTimeFormatter.ofPattern("yyyy-MM-dd' 'HH:mm:ss.SSSSSSXXX");

    /**
     * Returns the current timestamp in the benchmark log format.
     */
    public static String nowTs() {
        return OffsetDateTime.now().format(TS);
    }

    public static long agentSeed(long seed, int agentIndex) {
        return seed * 1_000_003L + agentIndex;
    }

    public static int agentIndex(String name) {
        if (name == null || !name.matches("agent\\d+")) {
            throw new IllegalArgumentException("Invalid benchmark agent name: " + name);
        }
        return Integer.parseInt(name.substring("agent".length()));
    }

    /**
     * Generates a random alphanumeric payload of the requested size.
     */
    public static String randomContent(int size, Random random) {
        if (size <= 0) return "";
        StringBuilder sb = new StringBuilder(size);
        for (int i = 0; i < size; i++) sb.append(ALNUM[random.nextInt(ALNUM.length)]);
        return sb.toString();
    }

    /**
     * Returns the local portion of an agent identifier, or the string
     * {@code null} if absent.
     */
    public static String safeName(AID aid) {
        if (aid == null) return "null";
        return aid.getLocalName();
    }

    /**
     * Logs a message in the Python benchmark format:
     * {@code sender;to;performative;reply_with;conversation_id;{S|R};timestamp}.
     */
    public static void logMessage(ACLMessage msg, String direction) {
        String sender = safeName(msg.getSender());
        sender = sender.split("@")[0];
        String to = safeName((AID)msg.getAllReceiver().next());
        to = to.split("@")[0];
        String perf = ACLMessage.getPerformative(msg.getPerformative());
        String replyWith = msg.getReplyWith();
        String convId = msg.getConversationId();
        System.out.printf("%s;%s;%s;%s;%s;%s;%s%n",
                sender, to, perf, replyWith, convId, direction, nowTs());
    }

    /**
     * Logs an agent lifecycle state with its timestamp.
     */
    public static void logInitMessage(String state, String agentName) {
        System.out.printf("init;%s;%s;%s%n", state, agentName, nowTs());
    }
}
