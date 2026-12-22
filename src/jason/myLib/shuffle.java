package jason.stdlib.myLib;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

import jason.asSemantics.DefaultInternalAction;
import jason.asSemantics.TransitionSystem;
import jason.asSemantics.Unifier;
import jason.asSyntax.ListTerm;
import jason.asSyntax.ListTermImpl;
import jason.asSyntax.Term;
import jason.stdlib.set_random_seed;

/** Shuffles a list with the agent's seeded workload generator. */
public class shuffle extends DefaultInternalAction {
    @Override
    public Object execute(TransitionSystem ts, Unifier un, Term[] args) throws Exception {
        if (args.length != 2 || !(args[0] instanceof ListTerm)) {
            throw new IllegalArgumentException("shuffle expects an input list and an output");
        }
        List<Term> values = new ArrayList<>(((ListTerm) args[0]).getAsList());
        Collections.shuffle(values, set_random_seed.getAgRandomIA(ts));
        ListTerm result = new ListTermImpl();
        result.addAll(values);
        return un.unifies(args[1], result);
    }
}
