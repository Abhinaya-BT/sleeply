# Sleeply Android app

This folder wraps your existing Django website in an Android app and adds
automatic sleep tracking. The website's pages, structure and CSS are used
as they are: the app simply opens your Sleeply site inside a native shell.

```
mobile/
  capacitor.config.json   <- put your website address here
  package.json
  www/index.html          <- only shown if the server address is not set
  plugins/sleeply-tracker <- the native Android code that detects sleep
```

## How the automatic tracking works

Android keeps a log of when the screen turned on and off. After you allow
"Usage access", Sleeply reads **only those screen on/off times** (never
which apps you use) and estimates your sleep as the longest stretch of the
night when the phone was left untouched.

When you open the app, it:

1. reads the last few days of screen events,
2. works out one sleep session per night,
3. sends them to Django (`/api/sleep/sync/`),
4. Django stores them as sleep records, and the Insights page analyses them.

Nothing runs in the background, so you do not need to start or stop
anything at night. Just leave the phone near the bed and open Sleeply in
the morning.

### Honest limits

* It estimates "phone untouched overnight", not true sleep. If you stay up
  without touching the phone, or sleep with it in use, the estimate is off.
* It cannot see sleep stages or heart rate. Quality is estimated from
  duration and bedtime only.
* Android keeps detailed events for a few days only, so open the app at
  least once a week.
* For real sleep stages you need a watch or band that writes to Health
  Connect (Android) or HealthKit (iPhone). That is the natural next step.

## Build and run

You need: Node.js 22+, JDK 21, Android Studio (Ladybug or newer), and a real
Android phone with USB debugging on. An emulator works for checking the
screens, but its screen events do not behave like a real night.

1. Apply the database change (adds three columns to sleep records):

   ```
   python manage.py migrate
   ```

2. Tell the app where your website lives. Edit `mobile/capacitor.config.json`:

   * Hosted site (recommended): `"url": "https://your-site.onrender.com"`
     and keep `"cleartext": false`.
   * Testing on your own computer: run Django with
     `python manage.py runserver 0.0.0.0:8000`, set
     `"url": "http://YOUR-COMPUTER-IP:8000"` and `"cleartext": true`, and
     start Django with `ALLOWED_HOSTS="127.0.0.1,localhost,YOUR-COMPUTER-IP"`.
     (Emulator only: use `http://10.0.2.2:8000`.)

3. Create and open the Android project:

   ```
   cd mobile
   npm install
   npx cap add android
   npx cap sync android
   npx cap open android
   ```

4. In Android Studio press Run with your phone connected.

5. In the app: log in, open **Sleep Tracking**, tap **Enable automatic
   tracking**, switch on **Sleeply** in the Usage access list, and go back.

6. Sleep with the phone nearby. In the morning open Sleeply: last night
   appears in Sleep Records and the Insights page.

If the build fails, read the first error in Android Studio's Build output.
`npx cap doctor` checks that your Capacitor versions match.

## Tests you can run without a phone

```
python -m unittest sleep.test_analysis        # insights and recommendations
```

The sleep estimator has a Java test:

```
cd mobile/plugins/sleeply-tracker
java -m jdk.compiler/com.sun.tools.javac.Main -d /tmp/out \
  android/src/main/java/app/sleeply/tracker/SleepEstimator.java tools/EstimatorCheck.java
java -cp /tmp/out EstimatorCheck
```

## Privacy

Sleep data is health information. It is stored in your Django database and
shown only to the signed-in user. The app reads screen on/off times only.
Use HTTPS for any deployed site.

## Not medical advice

The recommendations are general wellness tips, not medical advice. If you
are very tired despite enough sleep, or have sleep problems, talk to a doctor.
