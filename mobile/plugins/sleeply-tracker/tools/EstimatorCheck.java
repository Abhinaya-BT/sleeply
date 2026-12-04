import app.sleeply.tracker.SleepEstimator;
import app.sleeply.tracker.SleepEstimator.ScreenEvent;
import app.sleeply.tracker.SleepEstimator.Session;
import java.util.*;

public class EstimatorCheck {
    static TimeZone IST = TimeZone.getTimeZone("Asia/Kolkata");
    static int failures = 0;

    static long t(int day, int hour, int minute) {
        Calendar c = Calendar.getInstance(IST);
        c.clear();
        c.set(2026, Calendar.DECEMBER, day, hour, minute, 0);
        return c.getTimeInMillis();
    }
    static ScreenEvent on(int d, int h, int m) { return new ScreenEvent(t(d, h, m), true); }
    static ScreenEvent off(int d, int h, int m) { return new ScreenEvent(t(d, h, m), false); }

    static void check(String name, boolean ok) {
        System.out.println((ok ? "PASS " : "FAIL ") + name);
        if (!ok) failures++;
    }
    static String fmt(long ms) {
        Calendar c = Calendar.getInstance(IST); c.setTimeInMillis(ms);
        return String.format("%02d %02d:%02d", c.get(Calendar.DAY_OF_MONTH), c.get(Calendar.HOUR_OF_DAY), c.get(Calendar.MINUTE));
    }
    static List<Session> run(ScreenEvent... e) {
        return SleepEstimator.estimate(Arrays.asList(e), t(5, 12, 0), IST);
    }

    public static void main(String[] args) {
        // 1 normal night: phone down 23:10, picked up 07:05
        List<Session> s = run(on(1, 22, 30), off(1, 23, 10), on(2, 7, 5));
        check("normal night is found", s.size() == 1 && s.get(0).startMs == t(1, 23, 10) && s.get(0).endMs == t(2, 7, 5));

        // 2 quick 3am check (2 minutes) does not split the night
        s = run(off(1, 23, 0), on(2, 3, 0), off(2, 3, 2), on(2, 7, 0));
        check("quick 3am check is merged", s.size() == 1 && s.get(0).startMs == t(1, 23, 0) && s.get(0).endMs == t(2, 7, 0));

        // 3 a 40 minute wake-up splits the night; the longer part wins
        s = run(off(1, 23, 0), on(2, 2, 30), off(2, 3, 10), on(2, 7, 0));
        check("long wake-up keeps longest part", s.size() == 1 && s.get(0).startMs == t(2, 3, 10) && s.get(0).endMs == t(2, 7, 0));

        // 4 evening idle (TV) then phone use, then real sleep: real sleep wins
        s = run(off(1, 20, 15), on(1, 23, 50), off(2, 0, 30), on(2, 7, 0));
        check("longest overnight stretch wins over evening idle", s.size() == 1 && s.get(0).startMs == t(2, 0, 30));

        // 5 only 2 hours idle: nothing
        s = run(off(1, 23, 0), on(2, 1, 0));
        check("2 hour idle is not sleep", s.isEmpty());

        // 6 phone off for two whole days: unreliable, nothing
        s = run(off(1, 18, 0), on(3, 9, 0));
        check("multi-day idle is ignored", s.isEmpty());

        // 7 phone shut down overnight counts as idle (device-shutdown is sent as an off event)
        s = run(on(1, 22, 0), off(1, 23, 0), off(1, 23, 1), on(2, 7, 30));
        check("duplicate off events are fine", s.size() == 1 && s.get(0).startMs == t(1, 23, 0));

        // 8 two nights
        s = run(off(1, 23, 0), on(2, 7, 0), off(2, 23, 30), on(3, 6, 45));
        check("two nights give two sessions", s.size() == 2 && s.get(1).endMs == t(3, 6, 45));

        // 9 still idle now (in progress), range ends at toMs
        List<Session> inProgress = SleepEstimator.estimate(Arrays.asList(off(4, 23, 0)), t(5, 6, 0), IST);
        check("in-progress night is reported up to now", inProgress.size() == 1 && inProgress.get(0).endMs == t(5, 6, 0));

        // 10 unsorted events are handled
        s = run(on(2, 7, 5), off(1, 23, 10), on(1, 22, 30));
        check("unsorted events are sorted", s.size() == 1 && s.get(0).startMs == t(1, 23, 10));

        // 11 sleep starting after midnight (01:00 - 08:30) counts for that night
        s = run(on(2, 0, 50), off(2, 1, 0), on(2, 8, 30));
        check("after-midnight bedtime works", s.size() == 1 && s.get(0).endMs == t(2, 8, 30));

        // 12 long sleeper (10.5h) still accepted, 13h rejected
        s = run(off(1, 22, 0), on(2, 8, 30));
        check("10.5h sleep accepted", s.size() == 1);
        s = run(off(1, 20, 0), on(2, 12, 30));
        check("clipped to window, 16h window is over the cap and rejected", s.isEmpty());

        // 13 afternoon nap idle only: outside overnight window
        s = run(off(2, 13, 0), on(2, 18, 0));
        check("afternoon idle is not a night", s.isEmpty());

        // 14 no events
        check("no events gives nothing", run().isEmpty());

        // 15 window straddling: idle from 18:00 to 04:00 only counts from 20:00 -> 8h
        s = run(off(1, 18, 0), on(2, 4, 0));
        check("idle starting before the window is clipped to 20:00", s.size() == 1 && s.get(0).startMs == t(1, 20, 0) && s.get(0).endMs == t(2, 4, 0));

        for (Session x : run(off(1, 23, 10), on(2, 7, 5))) System.out.println("  example: " + fmt(x.startMs) + " -> " + fmt(x.endMs));
        System.out.println(failures == 0 ? "ALL PASSED" : failures + " FAILED");
        System.exit(failures == 0 ? 0 : 1);
    }
}
