package com.coldz.launcher;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.text.DateFormat;
import java.util.Date;

public class MainActivity extends Activity {
    private static final String[] THEMES = {"Ice", "Emerald", "Amethyst", "Lava"};
    private static final int[][] COLORS = {
            {0xFF38BDF8, 0xFF2563EB, 0xFF0B1D33},
            {0xFF34D399, 0xFF059669, 0xFF0A241C},
            {0xFFC084FC, 0xFF7C3AED, 0xFF1C1033},
            {0xFFFB923C, 0xFFDC2626, 0xFF2B120C}
    };
    private static final String[] BEDROCK = {"com.mojang.minecraftpe"};
    private static final String[] JAVA = {
            "org.angelauramc.amethyst", "org.angelauramc.amethyst.debug",
            "net.kdt.pojavlaunch", "net.kdt.pojavlaunch.debug"
    };
    private static final String BEDROCK_URL = "https://play.google.com/store/apps/details?id=com.mojang.minecraftpe";
    private static final String JAVA_URL = "https://github.com/AngelAuraMC/Amethyst-Android";

    private SharedPreferences prefs;
    private boolean fpsTab;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences("coldz", MODE_PRIVATE);
    }

    @Override
    protected void onResume() {
        super.onResume();
        draw(); // refresh after an install or a game session
    }

    private void draw() {
        int theme = prefs.getInt("theme", 0);
        int[] c = COLORS[theme];

        LinearLayout page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(20), dp(48), dp(20), dp(32));

        TextView title = text("COLDZ", 44, c[0]);
        title.setLetterSpacing(0.25f);
        page.addView(title);
        page.addView(text("Java + Bedrock launcher", 15, 0xFF94A3B8));

        LinearLayout tabs = new LinearLayout(this);
        tabs.setPadding(0, dp(20), 0, 0);
        String[] names = {"PLAY", "FPS BOOST"};
        for (int i = 0; i < names.length; i++) {
            final boolean fps = i == 1;
            TextView tab = text(names[i], 14, Color.WHITE);
            tab.setGravity(Gravity.CENTER);
            tab.setPadding(0, dp(12), 0, dp(12));
            tab.setBackground(fps == fpsTab ? gradient(c[0], c[1], 30) : gradient(0x18FFFFFF, 0x18FFFFFF, 30));
            tab.setOnClickListener(v -> {
                fpsTab = fps;
                draw();
            });
            LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
            p.setMargins(dp(3), 0, dp(3), 0);
            tabs.addView(tab, p);
        }
        page.addView(tabs);

        if (fpsTab) {
            page.addView(tip(c, "Java: add performance mods", "Use a Fabric profile with Lithium, ImmediatelyFast, FerriteCore and Entity Culling."));
            page.addView(tip(c, "Java: renderer", "In Amethyst, try the MobileGlues renderer. Sodium can crash on Android, so add it last and remove it if it does."));
            page.addView(tip(c, "Both: video settings", "Lower render distance and simulation distance first. Use fast graphics, fewer particles and no shaders."));
            page.addView(tip(c, "Both: your phone", "Close other apps, turn off battery saver, pick the highest screen refresh rate and keep the phone cool."));
        } else {
            page.addView(card(c, "Bedrock Edition", "Opens the official Minecraft app",
                    "bedrock", BEDROCK, BEDROCK_URL));
            page.addView(card(c, "Java Edition", "Runs through Amethyst or PojavLauncher",
                    "java", JAVA, JAVA_URL));

            TextView heading = text("Style", 18, Color.WHITE);
            heading.setPadding(0, dp(28), 0, dp(10));
            page.addView(heading);

            LinearLayout row = new LinearLayout(this);
            for (int i = 0; i < THEMES.length; i++) {
                final int index = i;
                TextView chip = text(THEMES[i], 13, Color.WHITE);
                chip.setGravity(Gravity.CENTER);
                chip.setPadding(0, dp(12), 0, dp(12));
                GradientDrawable bg = gradient(COLORS[i][0], COLORS[i][1], 14);
                if (i == theme) bg.setStroke(dp(3), Color.WHITE);
                chip.setBackground(bg);
                chip.setOnClickListener(v -> {
                    prefs.edit().putInt("theme", index).apply();
                    draw();
                });
                LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(0, -2, 1);
                p.setMargins(dp(3), 0, dp(3), 0);
                row.addView(chip, p);
            }
            page.addView(row);
        }

        TextView legal = text("Not an official Minecraft product. Not affiliated with Mojang or Microsoft.", 12, 0xFF64748B);
        legal.setPadding(0, dp(28), 0, 0);
        page.addView(legal);

        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        scroll.setBackground(gradient(c[2], 0xFF05070D, 0));
        scroll.addView(page);
        setContentView(scroll);
    }

    private View card(int[] c, String name, String info, String key, String[] packages, String url) {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(18), dp(18), dp(18), dp(18));
        GradientDrawable bg = gradient(0x22FFFFFF, 0x0AFFFFFF, 22);
        bg.setStroke(dp(1), (c[0] & 0x00FFFFFF) | 0x66000000);
        card.setBackground(bg);

        card.addView(text(name, 22, Color.WHITE));
        card.addView(text(info, 13, 0xFF94A3B8));

        long last = prefs.getLong(key, 0);
        String played = last == 0 ? "Not played yet" : "Last played "
                + DateFormat.getDateTimeInstance(DateFormat.MEDIUM, DateFormat.SHORT).format(new Date(last));
        card.addView(text(played, 12, c[0]));

        final Intent game = find(packages);
        TextView button = text(game != null ? "PLAY" : "INSTALL", 18, Color.WHITE);
        button.setGravity(Gravity.CENTER);
        button.setPadding(0, dp(14), 0, dp(14));
        button.setBackground(gradient(c[0], c[1], 16));
        button.setOnClickListener(v -> {
            if (game != null) {
                prefs.edit().putLong(key, System.currentTimeMillis()).apply();
                open(game);
            } else {
                open(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
            }
        });
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(-1, -2);
        bp.topMargin = dp(14);
        card.addView(button, bp);

        LinearLayout.LayoutParams cp = new LinearLayout.LayoutParams(-1, -2);
        cp.topMargin = dp(20);
        card.setLayoutParams(cp);
        return card;
    }

    private View tip(int[] c, String name, String body) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(18), dp(16), dp(18), dp(16));
        GradientDrawable bg = gradient(0x22FFFFFF, 0x0AFFFFFF, 18);
        bg.setStroke(dp(1), (c[0] & 0x00FFFFFF) | 0x66000000);
        box.setBackground(bg);
        box.addView(text(name, 16, c[0]));
        box.addView(text(body, 14, 0xFFCBD5E1));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2);
        p.topMargin = dp(14);
        box.setLayoutParams(p);
        return box;
    }

    private Intent find(String[] packages) {
        for (String name : packages) {
            Intent intent = getPackageManager().getLaunchIntentForPackage(name);
            if (intent != null) return intent;
        }
        return null;
    }

    private void open(Intent intent) {
        try {
            startActivity(intent);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Couldn't open it", Toast.LENGTH_LONG).show();
        }
    }

    private TextView text(String value, int size, int color) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (size >= 18) view.setTypeface(Typeface.DEFAULT_BOLD);
        return view;
    }

    private GradientDrawable gradient(int from, int to, int radius) {
        GradientDrawable d = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{from, to});
        d.setCornerRadius(dp(radius));
        return d;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
