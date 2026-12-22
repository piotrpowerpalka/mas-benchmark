package jason.stdlib.myLib;

import jason.asSemantics.DefaultInternalAction;
import jason.asSemantics.TransitionSystem;
import jason.asSemantics.Unifier;
import jason.asSyntax.NumberTerm;
import jason.asSyntax.Term;
import jason.stdlib.set_random_seed;

/** Seeds the agent's workload generator from the experiment seed and agent index. */
public class seed_random extends DefaultInternalAction {
    @Override
    public Object execute(TransitionSystem ts, Unifier un, Term[] args) throws Exception {
        if (args.length != 1 || !(args[0] instanceof NumberTerm)) {
            throw new IllegalArgumentException("seed_random expects one numeric seed");
        }
        String name = ts.getAgArch().getAgName();
        if (!name.matches("agent\\d+")) {
            throw new IllegalArgumentException("Invalid benchmark agent name: " + name);
        }
        long seed = (long) ((NumberTerm) args[0]).solve();
        long agentIndex = Long.parseLong(name.substring("agent".length()));
        set_random_seed.getAgRandomIA(ts).setSeed(seed * 1_000_003L + agentIndex);
        return true;
    }
}
