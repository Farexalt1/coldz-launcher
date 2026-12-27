"""Turns a checkout of Amethyst-Android into ColdZ Launcher. Usage: patch.py <engine dir>"""
import pathlib, re, sys

app = pathlib.Path(sys.argv[1]) / "app_pojavlauncher"
main = app / "src/main"

def edit(path, old, new, count=1):
    text = path.read_text()
    found = text.count(old)
    if found < 1 or (count and found != count):
        sys.exit(f"{path}: expected {count} of {old!r}, found {found}")
    path.write_text(text.replace(old, new))

# Name and app id, so it installs next to Amethyst
gradle = app / "build.gradle"
edit(gradle, 'applicationId "org.angelauramc.amethyst"', 'applicationId "com.coldz.client"')
edit(gradle, "applicationIdSuffix '.debug'", "")
edit(gradle, '"Amethyst (Debug)"', '"ColdZ Launcher"', 2)
for old in ("org.angelauramc.amethyst.debug", "org.angelauramc.amethyst.scoped.gamefolder.debug",
            "org.angelauramc.amethyst.scoped.controlfolder.debug"):
    new = old.replace("org.angelauramc.amethyst", "com.coldz.client").removesuffix(".debug")
    edit(gradle, f"'{old}'", f"'{new}'")
strings = main / "res/values/strings.xml"
edit(strings, ">Amethyst</string>", ">ColdZ Launcher</string>", 2)

# Colors
colors = main / "res/values/colors.xml"
for name, value in (("minebutton_color", "#2563EB"), ("background_app", "#0A1220"),
                    ("background_status_bar", "#0E1A2E"), ("background_bottom_bar", "#0E1A2E")):
    text = colors.read_text()
    text, n = re.subn(f'(name="{name}">)[^<]*', rf"\g<1>{value}", text)
    assert n == 1, name
    colors.write_text(text)

# Icon
(main / "res/drawable/coldz_icon.xml").write_text("""<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#0A1220" android:pathData="M0,0h108v108h-108z"/>
    <path android:fillColor="#38BDF8" android:pathData="M32,30h44v10L47,68h29v10H32V68l29,-28H32z"/>
</vector>
""")
manifest = main / "AndroidManifest.xml"
edit(manifest, '"@mipmap/ic_launcher"', '"@drawable/coldz_icon"')
edit(manifest, '"@mipmap/ic_launcher_round"', '"@drawable/coldz_icon"')
edit(manifest, "<application", '<queries><package android:name="com.mojang.minecraftpe" /></queries>\n    <application')

# Main screen: header, Bedrock, FPS and theme buttons
layout = main / "res/layout/fragment_launcher.xml"
extra = """
			<TextView
				android:id="@+id/coldz_header"
				android:layout_width="match_parent"
				android:layout_height="wrap_content"
				android:padding="16dp"
				android:text="COLDZ\\nJava + Bedrock"
				android:textColor="#FFFFFF"
				android:textSize="22sp"
				android:textStyle="bold"
				android:letterSpacing="0.15"
				app:layout_constraintTop_toTopOf="parent" />
"""
extra += """
			<LinearLayout
				android:id="@+id/coldz_tiles"
				android:layout_width="match_parent"
				android:layout_height="140dp"
				android:paddingHorizontal="8dp"
				app:layout_constraintTop_toBottomOf="@id/coldz_header">
"""
for ident, label in (("java_tile", "JAVA\\nTap to play"), ("bedrock_button", "BEDROCK\\nTap to play")):
    extra += f"""
				<TextView
					android:id="@+id/{ident}"
					android:layout_width="0dp"
					android:layout_height="match_parent"
					android:layout_weight="1"
					android:layout_margin="5dp"
					android:gravity="center"
					android:text="{label}"
					android:textColor="#FFFFFF"
					android:textSize="22sp"
					android:textStyle="bold" />
"""
extra += "			</LinearLayout>\n"
previous = "coldz_tiles"
for ident, label in (("mods_button", "Install Mods (Modrinth)"), ("fps_button", "FPS Boost"), ("theme_button", "Change Theme")):
    extra += f"""
			<com.kdt.mcgui.LauncherMenuButton
				android:id="@+id/{ident}"
				style="@style/LauncherMenuButton.Universal"
				android:layout_width="match_parent"
				android:text="{label}"
				app:layout_constraintTop_toBottomOf="@id/{previous}" />
"""
    previous = ident
marker = """			<com.kdt.mcgui.LauncherMenuButton
				android:id="@+id/news_button\""""
edit(layout, marker, extra + "\n" + marker + '\n				android:visibility="gone"')
edit(layout, 'android:id="@+id/discord_button"', 'android:id="@+id/discord_button"\n				android:visibility="gone"')
edit(layout, 'android:id="@+id/social_divider"', 'android:id="@+id/social_divider"\n				android:visibility="gone"')
edit(layout, 'app:layout_constraintTop_toBottomOf="@id/news_button"', 'app:layout_constraintTop_toBottomOf="@id/theme_button"')

fragment = main / "java/net/kdt/pojavlaunch/fragments/MainMenuFragment.java"
edit(fragment, "        mVersionSpinner = view.findViewById(R.id.mc_version_spinner);\n",
     """        mVersionSpinner = view.findViewById(R.id.mc_version_spinner);
        view.findViewById(R.id.bedrock_button).setOnClickListener(v -> playBedrock());
        view.findViewById(R.id.fps_button).setOnClickListener(v -> new AlertDialog.Builder(requireContext())
                .setTitle("FPS Boost")
                .setMessage("1. Make a Fabric profile and add Lithium, ImmediatelyFast, FerriteCore and Entity Culling.\\n\\n"
                        + "2. Try the MobileGlues renderer in settings.\\n\\n"
                        + "3. Lower render distance, use fast graphics and turn shaders off.\\n\\n"
                        + "4. Close other apps and turn off battery saver.")
                .setPositiveButton(android.R.string.ok, null)
                .show());
        view.findViewById(R.id.theme_button).setOnClickListener(v -> {
            SharedPreferences prefs = requireContext().getSharedPreferences("coldz", 0);
            prefs.edit().putInt("theme", (prefs.getInt("theme", 0) + 1) % COLDZ_THEMES.length).apply();
            applyTheme(view);
        });
        view.findViewById(R.id.java_tile).setOnClickListener(v -> view.findViewById(R.id.play_button).performClick());
        view.findViewById(R.id.mods_button).setOnClickListener(v -> openMods());
        applyTheme(view);
""")
edit(fragment, "    private File getCurrentProfileDirectory() {", """    // Ice, Emerald, Amethyst, Lava: accent, accent dark, background
    private static final int[][] COLDZ_THEMES = {
            {0xFF38BDF8, 0xFF2563EB, 0xFF0B1D33},
            {0xFF34D399, 0xFF059669, 0xFF0A241C},
            {0xFFC084FC, 0xFF7C3AED, 0xFF1C1033},
            {0xFFFB923C, 0xFFDC2626, 0xFF2B120C}
    };

    private void applyTheme(View view) {
        int[] c = COLDZ_THEMES[requireContext().getSharedPreferences("coldz", 0).getInt("theme", 0)];
        float dp = getResources().getDisplayMetrics().density;
        view.setBackground(rounded(c[2], 0xFF05070D, 0));
        ((TextView) view.findViewById(R.id.coldz_header)).setTextColor(c[0]);
        view.findViewById(R.id._background_display_view).setBackgroundColor(c[2]);
        view.findViewById(R.id.java_tile).setBackground(rounded(c[0], c[1], 22 * dp));
        view.findViewById(R.id.bedrock_button).setBackground(rounded(0xFF4ADE80, 0xFF166534, 22 * dp));
        int[] ids = {R.id.mods_button, R.id.fps_button, R.id.theme_button, R.id.custom_control_button,
                R.id.install_jar_button, R.id.share_logs_button, R.id.open_files_button};
        for (int id : ids) {
            View button = view.findViewById(id);
            GradientDrawable card = rounded(0x22FFFFFF, 0x0AFFFFFF, 18 * dp);
            card.setStroke((int) dp, (c[0] & 0x00FFFFFF) | 0x77000000);
            button.setBackground(card);
            ViewGroup.MarginLayoutParams params = (ViewGroup.MarginLayoutParams) button.getLayoutParams();
            params.setMargins((int) (12 * dp), (int) (4 * dp), (int) (12 * dp), (int) (4 * dp));
            button.setLayoutParams(params);
        }
        view.findViewById(R.id.play_button).setBackground(rounded(c[0], c[1], 18 * dp));
    }

    private GradientDrawable rounded(int from, int to, float radius) {
        GradientDrawable drawable = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{from, to});
        drawable.setCornerRadius(radius);
        return drawable;
    }

    private void openMods() {
        if (!hasOnlineProfile()) {
            hasNoOnlineProfileDialog(requireActivity());
            return;
        }
        String current = LauncherPreferences.DEFAULT_PREF.getString(LauncherPreferences.PREF_KEY_CURRENT_PROFILE, null);
        LauncherProfiles.load();
        MinecraftProfile profile = current == null ? null : LauncherProfiles.mainProfileJson.profiles.get(current);
        ColdZMods.open(requireActivity(), getCurrentProfileDirectory(), profile == null ? null : profile.lastVersionId);
    }

    private void playBedrock() {
        Intent game = requireContext().getPackageManager().getLaunchIntentForPackage("com.mojang.minecraftpe");
        if (game != null) startActivity(game);
        else Tools.openURL(requireActivity(), "https://play.google.com/store/apps/details?id=com.mojang.minecraftpe");
    }

    private File getCurrentProfileDirectory() {""")
edit(fragment, "import android.content.Intent;\n", """import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.drawable.GradientDrawable;
import android.view.ViewGroup;
import android.widget.TextView;
""")
source = pathlib.Path(__file__).parent / "ColdZMods.java"
(fragment.parent / "ColdZMods.java").write_text(source.read_text())
print("ColdZ patch applied")
