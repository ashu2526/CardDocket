package app.carddocket;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.KeyguardManager;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipDescription;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.graphics.Insets;
import android.hardware.biometrics.BiometricManager.Authenticators;
import android.hardware.biometrics.BiometricPrompt;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.PersistableBundle;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.View;
import android.view.ViewTreeObserver;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.File;

/** One window that shows CardDocket's own page. The Python app runs inside this app and answers only this window. */
public class MainActivity extends Activity {
    static final long GRACE = 2 * 60_000;   // time to pay in a UPI app and come back without unlocking again
    private static PyObject phone;
    private static volatile String home, demo;
    private static String key;

    WebView web;
    private FrameLayout box;
    private Button unlock;
    private SharedPreferences saved;
    private volatile int top, foot;
    private boolean ready, open, asking;
    private long left;

    private static synchronized void begin(Context c) {
        if (home != null) return;
        if (!Python.isStarted()) Python.start(new AndroidPlatform(c.getApplicationContext()));
        phone = Python.getInstance().getModule("phone");
        key = phone.get("KEY").toString();
        home = phone.callAttr("start", new File(c.getNoBackupFilesDir(), "cards").getPath()).toString();
    }

    private static synchronized String demo() {
        if (demo == null) demo = phone.callAttr("demo").toString();
        return demo;
    }

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        saved = getSharedPreferences("app", MODE_PRIVATE);
        getWindow().setDecorFitsSystemWindows(false);
        if (Build.VERSION.SDK_INT >= 33) setRecentsScreenshotEnabled(false);

        web = new WebView(this);
        web.setBackgroundColor(getColor(R.color.sky));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);
        web.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setGeolocationEnabled(false);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.addJavascriptInterface(new Phone(), "Phone");
        web.setWebViewClient(new Client());

        unlock = new Button(this);
        unlock.setText("Unlock CardDocket");
        unlock.setAllCaps(false);
        unlock.setTextSize(17);
        unlock.setTextColor(getColor(R.color.on_ink));
        unlock.setBackgroundResource(R.drawable.button);
        unlock.setVisibility(View.GONE);
        unlock.setOnClickListener(v -> ask());

        box = new FrameLayout(this);
        box.addView(web);
        FrameLayout.LayoutParams p = new FrameLayout.LayoutParams(dp(230), dp(56), Gravity.CENTER);
        box.addView(unlock, p);
        box.setOnApplyWindowInsetsListener((v, all) -> {
            Insets bars = all.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()), typing = all.getInsets(WindowInsets.Type.ime());
            v.setPadding(bars.left, 0, bars.right, typing.bottom);   // the page ends above the keyboard
            float d = getResources().getDisplayMetrics().density;
            top = Math.round(bars.top / d);
            foot = typing.bottom > 0 ? 0 : Math.round(bars.bottom / d);
            run("window.inset?.(" + top + "," + foot + ")");
            return WindowInsets.CONSUMED;
        });
        setContentView(box);
        bars("auto");
        if (Build.VERSION.SDK_INT >= 33) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);

        // keep the opening screen until there is something to show
        long from = SystemClock.elapsedRealtime();
        box.getViewTreeObserver().addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener() {
            @Override public boolean onPreDraw() {
                if (!ready && !closed() && SystemClock.elapsedRealtime() - from < 6000) return false;
                box.getViewTreeObserver().removeOnPreDrawListener(this);
                return true;
            }
        });
        new Thread(() -> {
            begin(this);
            runOnUiThread(this::show);
        }).start();
    }

    private void show() {
        if (isDestroyed()) return;
        CookieManager jar = CookieManager.getInstance();
        jar.setAcceptCookie(true);
        jar.setCookie(home, "key=" + key + "; Path=/; HttpOnly; SameSite=Strict", ok -> { if (!isDestroyed()) web.loadUrl(home); });
    }

    // ---- lock ----
    private boolean closed() { return !open && saved.getBoolean("lock", false); }

    @Override
    protected void onStart() {
        super.onStart();
        if (left > 0 && SystemClock.elapsedRealtime() - left > GRACE) open = false;
        if (!closed()) { cover(false); return; }
        cover(true);
        if (!asking) ask();
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (!asking) left = SystemClock.elapsedRealtime();
    }

    private void cover(boolean on) {
        web.setVisibility(on ? View.INVISIBLE : View.VISIBLE);
        unlock.setVisibility(on ? View.VISIBLE : View.GONE);
    }

    private void ask() {
        if (!getSystemService(KeyguardManager.class).isDeviceSecure()) {   // the phone no longer has a screen lock, so nothing is left to ask for
            saved.edit().putBoolean("lock", false).apply();
            cover(false);
            return;
        }
        asking = true;
        new BiometricPrompt.Builder(this).setTitle("Unlock CardDocket")
            .setAllowedAuthenticators(Authenticators.BIOMETRIC_WEAK | Authenticators.DEVICE_CREDENTIAL).build()
            .authenticate(new CancellationSignal(), getMainExecutor(), new BiometricPrompt.AuthenticationCallback() {
                @Override public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult r) { asking = false; open = true; left = 0; cover(false); }
                @Override public void onAuthenticationError(int code, CharSequence text) { asking = false; }
            });
    }

    // ---- window ----
    private int dp(int n) { return Math.round(n * getResources().getDisplayMetrics().density); }

    void run(String js) { web.evaluateJavascript(js, null); }

    /** light: dark icons on the pastel card page, also in dark mode. */
    private void bars(String look) {
        boolean night = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        WindowInsetsController c = getWindow().getInsetsController();
        if (c == null) return;
        int status = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS, nav = WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
        c.setSystemBarsAppearance("light".equals(look) || !night ? status : 0, status);
        c.setSystemBarsAppearance(night ? 0 : nav, nav);
    }

    private void back() {
        if (web.getVisibility() != View.VISIBLE || !ready) { moveTaskToBack(true); return; }
        web.evaluateJavascript("window.goBack?.()??false", done -> { if (!"true".equals(done)) moveTaskToBack(true); });
    }

    @SuppressWarnings("deprecation")
    @Override
    public void onBackPressed() { back(); }   // Android 12 and older

    @Override
    protected void onDestroy() {
        box.removeAllViews();
        web.destroy();
        super.onDestroy();
    }

    /** UPI links go to the UPI app that the person picks, web links to the browser. Nothing else leaves. */
    private void leave(Uri u) {
        Intent i = new Intent(Intent.ACTION_VIEW, u);
        try {
            if ("upi".equals(u.getScheme())) startActivity(Intent.createChooser(i, "Pay with"));
            else if ("https".equals(u.getScheme())) startActivity(i.addCategory(Intent.CATEGORY_BROWSABLE));
        } catch (ActivityNotFoundException e) {
            run("say('No app on this phone can open this', true)");
        }
    }

    private class Client extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            String u = r.getUrl().toString(), d = demo;
            if (u.startsWith(home) || d != null && u.startsWith(d)) return false;
            leave(r.getUrl());
            return true;
        }

        @Override public void onPageCommitVisible(WebView v, String url) { ready = true; box.invalidate(); }

        @Override
        public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            recreate();
            return true;
        }
    }

    /** What the page may ask of the phone. */
    private class Phone {
        @JavascriptInterface public String insets() { return top + "," + foot; }
        @JavascriptInterface public String home() { return home; }
        @JavascriptInterface public String demo() { return MainActivity.demo(); }
        @JavascriptInterface public String version() { return BuildConfig.VERSION_NAME; }
        @JavascriptInterface public void look(String l) { runOnUiThread(() -> bars(l)); }
        @JavascriptInterface public boolean locked() { return saved.getBoolean("lock", false); }

        @JavascriptInterface
        public boolean lock(boolean on) {
            if (on && !getSystemService(KeyguardManager.class).isDeviceSecure()) return false;
            open = true;
            saved.edit().putBoolean("lock", on).apply();
            return on;
        }

        @JavascriptInterface
        public void awake(boolean on) {
            runOnUiThread(() -> {
                if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            });
        }

        @JavascriptInterface
        public void copy(String text) {
            ClipData c = ClipData.newPlainText("CardDocket", text);
            PersistableBundle more = new PersistableBundle();
            more.putBoolean(Build.VERSION.SDK_INT >= 33 ? ClipDescription.EXTRA_IS_SENSITIVE : "android.content.extra.IS_SENSITIVE", true);
            c.getDescription().setExtras(more);
            getSystemService(ClipboardManager.class).setPrimaryClip(c);
        }

        @JavascriptInterface
        public void buzz(String kind) {
            int h = switch (kind) {
                case "yes" -> HapticFeedbackConstants.CONFIRM;
                case "no" -> HapticFeedbackConstants.REJECT;
                case "pluck" -> HapticFeedbackConstants.GESTURE_START;
                case "drop" -> HapticFeedbackConstants.GESTURE_END;
                default -> HapticFeedbackConstants.CLOCK_TICK;
            };
            runOnUiThread(() -> web.performHapticFeedback(h));
        }
    }
}
