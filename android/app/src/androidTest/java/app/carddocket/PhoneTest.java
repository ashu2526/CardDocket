package app.carddocket;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.KeyEvent;
import android.view.MotionEvent;

import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;

import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import org.json.JSONArray;
import org.junit.Test;
import org.junit.runner.RunWith;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/** Runs on an emulator, with made-up cards only. */
@RunWith(AndroidJUnit4.class)
public class PhoneTest {
    final Instrumentation ins = InstrumentationRegistry.getInstrumentation();
    final Context app = ins.getTargetContext();
    MainActivity a;

    @Test
    public void checks() throws Exception {
        File zip = new File(app.getCacheDir(), "check.zip");
        try (InputStream in = ins.getContext().getAssets().open("check.zip")) { Files.copy(in, zip.toPath(), StandardCopyOption.REPLACE_EXISTING); }
        if (!Python.isStarted()) Python.start(new AndroidPlatform(app));
        Python py = Python.getInstance();
        String to = new File(app.getCacheDir(), "check").getPath();
        py.getModule("zipfile").callAttr("ZipFile", zip.getPath()).callAttr("extractall", to);
        py.getModule("sys").get("path").callAttr("insert", 0, to + "/tests");
        String said = py.getModule("on_phone").callAttr("run").toString();
        tell(said);
        assertFalse(said, said.startsWith("FAILED"));
    }

    @Test
    public void screens() throws Exception {
        a = (MainActivity) ins.startActivitySync(new Intent(app, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        until("!!document.querySelector('h1')");
        nap(2500);
        shot("1-start");
        assertEquals("the key must not be readable by the page", "\"\"", js("document.cookie"));
        tap("button.alt");
        until("typeof S!='undefined'&&S?.demo&&!!document.querySelector('.first')");
        nap(3000);
        shot("2-bills");
        tell("FACTS " + js("JSON.stringify({size:[innerWidth,innerHeight,devicePixelRatio],insets:Phone.insets(),dark:matchMedia('(prefers-color-scheme:dark)').matches,chrome:navigator.userAgent.match(/Chrome.[0-9]+/)[0],"
            + "font:document.fonts.check('600 20px Anek','₹1'),morph:!!document.startViewTransition,field:getComputedStyle(document.documentElement).backgroundColor,hello:document.querySelector('.hello').getBoundingClientRect().top,"
            + "total:document.querySelector('.total').getBoundingClientRect().right,weights:line.w.map(b=>[Math.round(b.x),Math.round(b.y),b.r]),bar:document.querySelector('#nav div').getBoundingClientRect().bottom,sideways:document.documentElement.scrollWidth-innerWidth})"));
        assertEquals("the page starts under the status bar", "true", js("document.querySelector('.hello').getBoundingClientRect().top>=+Phone.insets().split(',')[0]&&+Phone.insets().split(',')[0]>10"));
        assertEquals("the bar at the foot is clear of the gesture area", "true", js("document.querySelector('#nav div').getBoundingClientRect().bottom<=innerHeight-+Phone.insets().split(',')[1]"));
        js("window.frames=0;line.pluck(500);{const t0=performance.now(),f=t=>{frames++;if(t-t0<1500)requestAnimationFrame(f)};requestAnimationFrame(f)}");
        nap(2500);
        tell("FACTS frames in 1.5 s on a slow emulator: " + js("frames"));

        tap(".first");
        until("open!=null&&!!document.querySelector('.bars')");
        nap(1500);
        shot("3-card");
        tap(".go");
        until("document.querySelector('#d').open");
        nap(1200);
        shot("4-pay");
        ins.sendKeyDownUpSync(KeyEvent.KEYCODE_BACK);
        until("!document.querySelector('#d').open&&open!=null");
        ins.sendKeyDownUpSync(KeyEvent.KEYCODE_BACK);
        until("open==null");
        nap(1500);

        tap("[data-t=spends]");
        until("!!document.querySelector('.split')");
        nap(1200);
        shot("5-spends");
        tap(".seek input");
        nap(2500);
        ins.sendStringSync("zep");
        until("document.querySelector('.seek input').value=='zep'&&document.activeElement.matches('.seek input')");
        nap(800);
        shot("6-search");
        tell("FACTS with the keyboard open, height " + js("innerHeight") + " and results " + js("document.querySelectorAll('.sheet .r').length"));
        assertEquals("the page ends above the keyboard", "true", js("innerHeight<screen.height*.75"));
        js("document.activeElement.blur()");
        nap(1500);
        tap("[data-t=set]");
        until("tab=='set'");
        nap(1500);
        shot("7-settings");
        js("open==null&&go('bills')");
        nap(1500);
        js("say('A message at the top')");
        nap(400);
        shot("8-message");
        leaves("upi://pay?pa=made-up@example&am=1.00&cu=INR", Intent.ACTION_CHOOSER, null, 1);
        leaves("https://example.com/", Intent.ACTION_VIEW, "https", 1);
        leaves("intent://x#Intent;scheme=tel;end", Intent.ACTION_VIEW, "tel", 0);
        assertTrue(js("location.href").startsWith("\"http://127.0.0.1:"));
        assertEquals("nothing went wrong on the page", "[]", js("window.wrong||[]"));
    }

    /** Needs a phone with the PIN 1234. */
    @Test
    public void lock() throws Exception {
        Intent start = new Intent(app, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        a = (MainActivity) ins.startActivitySync(start);
        until("!!document.querySelector('h1')");
        assertEquals("true", js("Phone.lock(true)"));
        ins.runOnMainSync(a::finish);
        nap(1500);
        a = (MainActivity) ins.startActivitySync(start);
        nap(3500);
        assertFalse("the cards are covered", showing());
        shot("9-locked");
        ins.getUiAutomation().executeShellCommand("input text 1234").close();
        nap(1200);
        ins.getUiAutomation().executeShellCommand("input keyevent 66").close();
        for (int i = 0; i < 40 && !showing(); i++) nap(250);
        shot("9-unlocked");
        assertTrue("the right PIN opens them", showing());
        until("!!document.querySelector('h1')");
        assertEquals("false", js("Phone.lock(false)"));
        tell("FACTS lock covers the page and the PIN opens it");
    }

    boolean showing() {
        boolean[] on = new boolean[1];
        ins.runOnMainSync(() -> on[0] = a.web.getVisibility() == android.view.View.VISIBLE);
        return on[0];
    }

    void leaves(String url, String action, String scheme, int times) throws Exception {
        IntentFilter f = new IntentFilter(action);
        if (scheme != null) { f.addDataScheme(scheme); f.addCategory(Intent.CATEGORY_BROWSABLE); }
        Instrumentation.ActivityMonitor m = ins.addMonitor(f, new Instrumentation.ActivityResult(0, null), true);
        js("location.href=" + org.json.JSONObject.quote(url));
        nap(1500);
        assertEquals(url, times, m.getHits());
        ins.removeMonitor(m);
    }

    String js(String code) throws Exception {
        String[] out = new String[1];
        CountDownLatch done = new CountDownLatch(1);
        ins.runOnMainSync(() -> a.web.evaluateJavascript(code, r -> { out[0] = r; done.countDown(); }));
        assertTrue("no answer: " + code, done.await(20, TimeUnit.SECONDS));
        return out[0];
    }

    void until(String code) throws Exception {
        long end = SystemClock.elapsedRealtime() + 60_000;
        while (!"true".equals(js("try{!!(" + code + ")}catch(e){false}"))) {
            if (SystemClock.elapsedRealtime() > end) { shot("stuck"); throw new AssertionError("waited too long for " + code + " wrong: " + js("JSON.stringify(window.wrong||0)+document.body?.innerText?.slice(0,300)")); }
            nap(150);
        }
    }

    /** A real touch, in the middle of the first element that matches. */
    void tap(String css) throws Exception {
        JSONArray r = new JSONArray(js("(()=>{const e=[...document.querySelectorAll('" + css + "')].find(e=>e.offsetWidth);e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2,devicePixelRatio]})()"));
        float x = (float) (r.getDouble(0) * r.getDouble(2)), y = (float) (r.getDouble(1) * r.getDouble(2));
        int[] at = new int[2];
        ins.runOnMainSync(() -> a.web.getLocationOnScreen(at));
        long t = SystemClock.uptimeMillis();
        for (int k : new int[]{MotionEvent.ACTION_DOWN, MotionEvent.ACTION_UP}) {
            MotionEvent e = MotionEvent.obtain(t, SystemClock.uptimeMillis(), k, x + at[0], y + at[1], 0);
            ins.sendPointerSync(e);
            e.recycle();
            nap(60);
        }
    }

    void shot(String name) throws Exception {
        Bitmap b = ins.getUiAutomation().takeScreenshot();
        String mode = InstrumentationRegistry.getArguments().getString("mode", "light");
        try (FileOutputStream f = new FileOutputStream(new File(app.getExternalFilesDir(null), mode + "-" + name + ".png"))) { b.compress(Bitmap.CompressFormat.PNG, 90, f); }
    }

    void tell(String text) {
        Bundle b = new Bundle();
        b.putString(Instrumentation.REPORT_KEY_STREAMRESULT, "\n" + text);
        ins.sendStatus(0, b);
    }

    static void nap(long ms) { SystemClock.sleep(ms); }
}
