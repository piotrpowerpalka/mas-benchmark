package pl.pw.agentbench;

import jadex.base.IPlatformConfiguration;
import jadex.base.PlatformConfigurationHandler;
import jadex.base.Starter;

/** Configures and starts the Jadex benchmark platform. */
public class Main {
    /**
     * Parses benchmark configuration, creates the selected worker agents, and
     * starts the platform.
     *
     * @param args benchmark command-line arguments
     */
    public static void main(String[] args) {
        BenchmarkConfig.fromArgs(args);

        IPlatformConfiguration config = PlatformConfigurationHandler.getMinimal();
        config.setGui(BenchmarkConfig.gui);

        for (int i = 0; i < BenchmarkConfig.numAgents; i++) {
            switch (BenchmarkConfig.communicationType) {
                case "inform":
                    config.addComponent(InformAgent.class);
                    break;
                case "query":
                    config.addComponent(QueryAgent.class);
                    break;
                case "cfp":
                case "negotiation":
                    config.addComponent(CfpAgent.class);
                    break;
                default:
                    throw new IllegalArgumentException("Unsupported communication type: " + BenchmarkConfig.communicationType);
            }
        }

        if (BenchmarkConfig.startInitAgent) {
            config.addComponent(InitAgent.class);
        }

        System.out.println("Starting JADEX benchmark...");
        Starter.createPlatform(config).get();
    }
}
