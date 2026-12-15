

import jade.core.Profile;
import jade.core.ProfileImpl;
import jade.core.Runtime;
import jade.wrapper.AgentController;
import jade.wrapper.ContainerController;

/**
 * Launches a JADE container and the agents selected by the benchmark CLI.
 */
public class Main {
    /**
     * Starts the benchmark from command-line configuration.
     *
     * @param args benchmark options
     * @throws Exception if the JADE runtime or an agent cannot be started
     */
    public static void main(String[] args) throws Exception {
        System.out.println("Starting...");

        Config cfg = Config.fromCli(args);

        // Configure the JADE runtime and its container profile.
        Runtime rt = Runtime.instance();
        rt.setCloseVM(true);

        Profile p = new ProfileImpl();
        // Remote runs must provide the appropriate main host; server remains part of the CLI contract.
        p.setParameter(Profile.MAIN_HOST, cfg.server);
        p.setParameter(Profile.GUI, "false");
        p.setParameter(Profile.MAIN_PORT, "1099");
        p.setParameter(Profile.LOCAL_HOST, System.getenv().getOrDefault("JADE_LOCAL_HOST", cfg.containerName));

        // Create an agent container; deployment decides whether it joins a remote main container.
        ContainerController main = rt.createAgentContainer(p);

        // Start each benchmark agent in the configured range.
        for (int cnt = cfg.fromAg; cnt <= cfg.toAg; cnt++) {
            String aname = "agent" + cnt;
            Tools.logInitMessage("initializing", aname);
            String acl;

            System.out.println("|" + cfg.communicationType + "|");

            if (cfg.communicationType.equals("inform")){
                acl = "InformAgent";
            } else if (cfg.communicationType.equals("query")){
                acl = "QueryAgent";
            } else if (cfg.communicationType.equals("cfp")){
                acl = "CfpAgent";
            } else {
                throw new IllegalArgumentException("Unsupported communication-type: " + cfg.communicationType);
            }

            Object[] agentArgs = cfg.toAgentArgs();
            AgentController ac = main.createNewAgent(aname, acl, agentArgs);
            Tools.logInitMessage("running", aname);
            ac.start();
        }

        if (cfg.initAg == 1) {
            String iname = "agent-init";
            Tools.logInitMessage("initializing", iname);
            AgentController init = main.createNewAgent(iname, InitAgent.class.getName(), cfg.toAgentArgs());
            Tools.logInitMessage("running", iname);
            init.start();
        }
    }
}