package haier.ktv;

import android.animation.Animator;
import android.animation.AnimatorListenerAdapter;
import android.os.StatFs;
import android.view.View;
import android.view.ViewGroup.MarginLayoutParams;
import android.view.ViewPropertyAnimator;
import java.io.IOException;
import java.io.File;
import java.net.URI;
import java.nio.charset.Charset;
import java.security.GeneralSecurityException;
import java.security.Provider;
import java.security.cert.CertificateFactory;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicInteger;
import javax.net.ssl.*;
import org.conscrypt.Conscrypt;

/** API 15 replacements used by the version-pinned local APK patch. */
public final class Compat {
    public static final Charset UTF_8 = Charset.forName("UTF-8");
    public static final Charset ISO_8859_1 = Charset.forName("ISO-8859-1");
    private static final AtomicInteger next = new AtomicInteger(1);
    public static int generateViewId() {
        for (;;) {
            int id = next.get();
            if (next.compareAndSet(id, id == 0xffffff ? 1 : id + 1)) return id;
        }
    }
    public static boolean equals(Object a, Object b) { return a == b || (a != null && a.equals(b)); }
    public static int hash(Object[] a) { return Arrays.hashCode(a); }
    public static Object requireNonNull(Object a) {
        if (a == null) throw new NullPointerException();
        return a;
    }
    public static String toString(Object a) { return String.valueOf(a); }
    public static int compare(int a, int b) { return a < b ? -1 : a == b ? 0 : 1; }
    public static boolean isSurrogate(char c) { return c >= 0xd800 && c <= 0xdfff; }
    /** The stock ASCII query only searches the two pinyin fields. */
    public static String includeTitle(String condition, String query, String alias,
                                      java.util.ArrayList<String> args) {
        for (int i = 0; i < query.length(); i++) {
            if (query.charAt(i) >= 128) return condition;
        }
        args.add(query);
        return "(" + condition + " OR " + alias + "name = ? COLLATE NOCASE)";
    }
    public static void closeSocket(java.net.Socket socket, Throwable previous) throws IOException {
        if (socket == null) return;
        try { socket.close(); }
        catch (IOException error) { if (previous == null) throw error; }
    }
    public static void closeCursor(android.database.Cursor cursor, Throwable previous) {
        if (cursor == null) return;
        try { cursor.close(); }
        catch (RuntimeException error) { if (previous == null) throw error; }
    }
    public static void addSuppressed(Throwable cause, Throwable secondary) {
        // Dalvik 4.0 has no suppressed exceptions. Preserve the primary exception.
    }
    public static void setMarginStart(MarginLayoutParams p, int px) { p.leftMargin = px; }
    public static void setMarginEnd(MarginLayoutParams p, int px) { p.rightMargin = px; }
    public static void setImportantForAccessibility(View v, int mode) { /* added in API 16 */ }
    public static boolean isAttachedToWindow(View v) { return v.getWindowToken() != null; }
    public static long getAvailableBytes(StatFs fs) {
        return (long) fs.getAvailableBlocks() * fs.getBlockSize();
    }
    public static ViewPropertyAnimator withEndAction(final ViewPropertyAnimator a, final Runnable r) {
        return a.setListener(new AnimatorListenerAdapter() {
            boolean cancelled;
            public void onAnimationCancel(Animator animator) { cancelled = true; }
            public void onAnimationEnd(Animator animator) {
                a.setListener(null);
                if (!cancelled) r.run();
            }
        });
    }
    public static boolean isEnabled() { return false; }
    public static void beginSection(String name) {}
    public static void endSection() {}
    private static volatile File selectedDb;
    public static synchronized File database(File root) {
        if (selectedDb != null) return selectedDb;
        File[] volumes = new File("/mnt/usb").listFiles();
        if (volumes != null) for (File volume : volumes) {
            File dir = new File(volume, "MaidongKTV/database");
            File db = new File(dir, "muse.db");
            if (db.isFile() && db.canRead() || dir.isDirectory() && canSync(db))
                return selectedDb = db;
        }
        return selectedDb = new File(root, "database/muse.db");
    }
    public static boolean canSync(File file) {
        File dir = file.getParentFile();
        if (!dir.exists()) dir = dir.getParentFile();
        return dir != null && dir.canWrite() && dir.getUsableSpace() >= 1700L * 1024 * 1024;
    }
    public static boolean isLaidOut(View v) { return v.getWidth() > 0 && v.getHeight() > 0; }
    public static boolean isInLayout(View v) { return false; }
    public static boolean isLayoutDirectionResolved(View v) { return true; }
    public static int getLayoutDirection(View v) { return 0; }
    public static int getLayoutDirection(MarginLayoutParams v) { return 0; }
    public static int getLayoutDirection(android.content.res.Configuration v) { return 0; }
    public static int getLayoutDirection(android.graphics.drawable.Drawable d) { return 0; }
    public static void setLayoutDirection(View v, int d) {}
    public static void setLayoutDirection(MarginLayoutParams p, int d) {}
    public static void setLayoutDirection(android.content.res.Configuration c, java.util.Locale l) {}
    public static boolean setLayoutDirection(android.graphics.drawable.Drawable d, int direction) { return false; }
    public static void setLocale(android.content.res.Configuration c, java.util.Locale l) { c.locale=l; }
    public static boolean isAutoMirrored(android.graphics.drawable.Drawable d) { return false; }
    public static void setAutoMirrored(android.graphics.drawable.Drawable d, boolean enabled) {}
    public static int getImportantForAccessibility(View v) { return 0; }
    public static int getAccessibilityLiveRegion(View v) { return 0; }
    public static void setAccessibilityLiveRegion(View v, int mode) {}
    public static void setContentChangeTypes(android.view.accessibility.AccessibilityEvent e, int mode) {}
    public static java.util.Locale getTextLocale(android.widget.TextView v) { return java.util.Locale.getDefault(); }
    public static java.util.Locale getTextLocale(android.graphics.Paint p) { return java.util.Locale.getDefault(); }
    public static void setTextLocale(android.widget.TextView v, java.util.Locale locale) {}
    public static int getTextDirection(View v) { return 3; }
    public static int getTextAlignment(View v) { return 1; }
    public static void setTextDirection(View v, int d) {}
    public static void setTextAlignment(View v, int a) {}
    public static int getMinimumWidth(View v) { return 0; }
    public static int getMinimumHeight(View v) { return 0; }
    public static boolean isPaddingRelative(View v) { return false; }
    public static boolean getFitsSystemWindows(View v) { return false; }
    public static void setHasTransientState(View v, boolean b) {}
    public static boolean hasTransientState(View v) { return false; }
    public static void cancelPendingInputEvents(View v) {}
    public static int getMaxLines(android.widget.TextView v) { return -1; }
    public static int getMinLines(android.widget.TextView v) { return -1; }
    public static boolean getIncludeFontPadding(android.widget.TextView v) { return true; }
    public static float getLineSpacingExtra(android.widget.TextView v) { return 0f; }
    public static float getLineSpacingMultiplier(android.widget.TextView v) { return 1f; }
    private static class TLS {
        static final Provider provider = Conscrypt.newProvider();
    }
    public static CertificateFactory certificates(String name) throws GeneralSecurityException {
        return CertificateFactory.getInstance(name, TLS.provider);
    }
    public static SSLContext context(String name) throws GeneralSecurityException {
        return SSLContext.getInstance(name, TLS.provider);
    }
    public static void handshake(SSLSocket s, URI uri) throws IOException {
        s.startHandshake();
        if (!HttpsURLConnection.getDefaultHostnameVerifier().verify(uri.getHost(), s.getSession())) {
            s.close();
            throw new SSLPeerUnverifiedException("KTV host mismatch");
        }
    }
}
