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

# Main screen: our own layout, for upright and sideways
def button(ident, label, icon="", extra=""):
    icon = f'android:drawableStart="{icon}"' if icon else ""
    return f"""<com.kdt.mcgui.LauncherMenuButton android:id="@+id/{ident}" style="@style/LauncherMenuButton.Universal"
        android:layout_width="0dp" android:layout_weight="1" android:layout_margin="4dp" android:text="{label}" {icon} {extra}/>"""

def row(*items):
    return ('<LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content">'
            + "".join(items) + "</LinearLayout>")

def text(ident, label, extra):
    return f'<TextView android:id="@+id/{ident}" android:gravity="center" android:text="{label}" android:textColor="#FFFFFF" android:textStyle="bold" {extra}/>'

def column(ident, content, extra=""):
    name = f'android:id="@+id/{ident}"' if ident else ""
    return f'<LinearLayout {name} android:orientation="vertical" android:layout_width="match_parent" android:layout_height="wrap_content" {extra}>{content}</LinearLayout>'

def screen(sideways):
    wide = 'android:layout_width="match_parent"'
    grow = 'android:layout_height="0dp" android:layout_weight="1"'
    hero = f"""<LinearLayout android:id="@+id/hero" android:orientation="vertical" android:gravity="bottom" android:padding="20dp"
        {wide} android:layout_height="{'150dp' if sideways else '260dp'}">
        <TextView android:id="@+id/coldz_header" android:layout_width="wrap_content" android:layout_height="wrap_content"
            android:text="COLDZ LAUNCHER" android:letterSpacing="0.3" android:textStyle="bold" android:textSize="13sp"/>
        <TextView android:id="@+id/hero_title" android:layout_width="wrap_content" android:layout_height="wrap_content"
            android:textColor="#FFFFFF" android:textStyle="bold" android:textSize="30sp"/>
        <TextView android:id="@+id/hero_subtitle" android:layout_width="wrap_content" android:layout_height="wrap_content"
            android:textColor="#CCFFFFFF" android:textSize="13sp"/>
    </LinearLayout>"""
    version = f"""<LinearLayout android:layout_height="52dp" android:layout_width="{'0dp' if sideways else 'match_parent'}" {'android:layout_weight="1"' if sideways else ''}>
        <com.kdt.mcgui.mcVersionSpinner android:id="@+id/mc_version_spinner" android:layout_width="0dp" android:layout_weight="1"
            android:layout_height="match_parent" android:background="@android:color/transparent" android:drawableEnd="@drawable/spinner_arrow"
            app:drawableEndSize="@dimen/padding_heavy" app:drawableStartIntegerScaling="true"
            app:drawableStartSize="@dimen/_36sdp" app:drawableEndPadding="@dimen/_1sdp"/>
        <ImageButton android:id="@+id/edit_profile_button" android:layout_width="44dp" android:layout_height="match_parent"
            android:background="?android:attr/selectableItemBackground" android:src="@drawable/ic_edit_profile"/>
    </LinearLayout>"""
    play = f"""<com.kdt.mcgui.MineButton android:id="@+id/play_button" android:layout_width="{'220dp' if sideways else 'match_parent'}"
        android:layout_height="60dp" android:text="PLAY" android:textSize="22sp"/>"""
    spacer = '<View android:layout_width="0dp" android:layout_height="1dp" android:layout_weight="1"/>'
    bar = version + play + spacer if sideways else play + version
    dock = f"""<LinearLayout android:id="@+id/java_bar" android:orientation="{'horizontal' if sideways else 'vertical'}" android:gravity="center"
        android:padding="8dp" android:background="#99000000" {wide} android:layout_height="wrap_content">{bar}</LinearLayout>
    <com.kdt.mcgui.MineButton android:id="@+id/bedrock_button" android:layout_width="{'260dp' if sideways else 'match_parent'}"
        android:layout_height="60dp" android:layout_gravity="center_horizontal" android:layout_margin="8dp" android:text="PLAY" android:textSize="22sp"/>"""
    cards = (column("java_home", row(button("mods_button", "Get Mods", "@drawable/ic_add")))
             + column("bedrock_panel", row(button("server_button", "Add Server"), button("import_button", "Import Pack"))
                      + row(button("update_button", "Get / Update")))
             + row(button("fps_button", "FPS Boost")))
    home = f"""<LinearLayout android:id="@+id/page_home" android:orientation="vertical" {wide} android:layout_height="match_parent">
        <ScrollView {wide} {grow}>{column("", hero + column("", cards, 'android:padding="4dp"'))}</ScrollView>{dock}</LinearLayout>"""
    tools = (column("java_panel", row(button("open_files_button", "Files", "@drawable/ic_folder"),
                                      button("custom_control_button", "Controls", "@drawable/ic_menu_custom_controls"))
                    + row(button("install_jar_button", "Run .jar", "@drawable/ic_menu_install_jar"),
                          button("share_logs_button", "Share logs", "@android:drawable/ic_menu_share")))
             + row(button("theme_button", "Change Color"))
             + row(button("news_button", "Wiki", extra='android:visibility="gone"'),
                   button("discord_button", "Discord", extra='android:visibility="gone"'))
             + f'<TextView {wide} android:layout_height="wrap_content" android:padding="12dp" android:textColor="#88FFFFFF" android:textSize="11sp" android:text="Java engine: Amethyst (LGPL-3.0). Not an official Minecraft product."/>')
    pages = f"""<FrameLayout {wide} {grow}>{home}
        <ScrollView android:id="@+id/page_tools" {wide} android:layout_height="match_parent" android:visibility="gone">{column("", tools)}</ScrollView></FrameLayout>"""
    top = "".join(text(i, t, 'android:layout_width="0dp" android:layout_weight="1" android:layout_height="40dp" android:textSize="14sp"')
                  for i, t in (("nav_home", "PLAY"), ("nav_mods", "MODS"), ("nav_tools", "TOOLS")))
    top = f'<LinearLayout {wide} android:layout_height="wrap_content">{top}</LinearLayout>'
    if sideways:
        size = f'{wide} android:layout_height="52dp" android:layout_margin="4dp" android:textSize="13sp"'
    else:
        size = 'android:layout_width="0dp" android:layout_weight="1" android:layout_height="44dp" android:layout_margin="4dp" android:textSize="14sp"'
    editions = text("tab_java", "JAVA", size) + text("tab_bedrock", "BEDROCK", size)
    if sideways:
        body = f"""<LinearLayout android:id="@+id/fragment_menu_main" {wide} android:layout_height="match_parent">
            <LinearLayout android:orientation="vertical" android:layout_width="112dp" android:layout_height="match_parent" android:background="#99000000">{editions}</LinearLayout>
            <LinearLayout android:orientation="vertical" android:layout_width="0dp" android:layout_weight="1" android:layout_height="match_parent">{top}{pages}</LinearLayout>
        </LinearLayout>"""
    else:
        body = f"""<LinearLayout android:id="@+id/fragment_menu_main" android:orientation="vertical" {wide} android:layout_height="match_parent">
            <LinearLayout {wide} android:layout_height="wrap_content" android:paddingHorizontal="4dp" android:background="#99000000">{editions}</LinearLayout>
            {top}{pages}</LinearLayout>"""
    ns = 'xmlns:android="http://schemas.android.com/apk/res/android" xmlns:app="http://schemas.android.com/apk/res-auto"'
    return '<?xml version="1.0" encoding="utf-8"?>\n' + body.replace("<LinearLayout", f"<LinearLayout {ns}", 1)

(main / "res/layout/fragment_launcher.xml").write_text(screen(False))
(main / "res/layout-land/fragment_launcher.xml").write_text(screen(True))
edit(manifest, 'android:name=".LauncherActivity"', 'android:name=".LauncherActivity"\n            android:screenOrientation="fullSensor"')

fragment = main / "java/net/kdt/pojavlaunch/fragments/MainMenuFragment.java"
edit(fragment, "        mVersionSpinner = view.findViewById(R.id.mc_version_spinner);\n",
     """        mVersionSpinner = view.findViewById(R.id.mc_version_spinner);
        view.findViewById(R.id.bedrock_button).setOnClickListener(v -> playBedrock());
        view.findViewById(R.id.mods_button).setOnClickListener(v -> openMods());
        view.findViewById(R.id.server_button).setOnClickListener(v -> addServer());
        view.findViewById(R.id.import_button).setOnClickListener(v -> importPack.launch(new String[]{"*/*"}));
        view.findViewById(R.id.update_button).setOnClickListener(v -> Tools.openURL(requireActivity(),
                "https://play.google.com/store/apps/details?id=com.mojang.minecraftpe"));
        view.findViewById(R.id.nav_home).setOnClickListener(v -> showPage(view, false));
        view.findViewById(R.id.nav_tools).setOnClickListener(v -> showPage(view, true));
        view.findViewById(R.id.nav_mods).setOnClickListener(v -> {
            if (coldzPrefs().getBoolean("bedrock", false)) importPack.launch(new String[]{"*/*"});
            else openMods();
        });
        view.findViewById(R.id.tab_java).setOnClickListener(v -> selectTab(view, false));
        view.findViewById(R.id.tab_bedrock).setOnClickListener(v -> selectTab(view, true));
        view.findViewById(R.id.fps_button).setOnClickListener(v -> new AlertDialog.Builder(requireContext())
                .setTitle("FPS Boost")
                .setMessage("1. Java: make a Fabric profile and add Lithium, ImmediatelyFast, FerriteCore and Entity Culling.\\n\\n"
                        + "2. Java: try the MobileGlues renderer in settings.\\n\\n"
                        + "3. Lower render distance, use fast graphics and turn shaders off.\\n\\n"
                        + "4. Close other apps and turn off battery saver.")
                .setPositiveButton(android.R.string.ok, null)
                .show());
        view.findViewById(R.id.theme_button).setOnClickListener(v -> {
            SharedPreferences prefs = coldzPrefs();
            prefs.edit().putInt("theme", (prefs.getInt("theme", 0) + 1) % COLDZ_THEMES.length).apply();
            applyTheme(view);
        });
        applyTheme(view);
        showPage(view, false);
""")
edit(fragment, "    private File getCurrentProfileDirectory() {", """    // Ice, Emerald, Amethyst, Lava: accent, accent dark, background
    private static final int[][] COLDZ_THEMES = {
            {0xFF38BDF8, 0xFF2563EB, 0xFF0B1D33},
            {0xFF34D399, 0xFF059669, 0xFF0A241C},
            {0xFFC084FC, 0xFF7C3AED, 0xFF1C1033},
            {0xFFFB923C, 0xFFDC2626, 0xFF2B120C}
    };

    private SharedPreferences coldzPrefs() {
        return requireContext().getSharedPreferences("coldz", 0);
    }

    private void selectTab(View view, boolean bedrock) {
        coldzPrefs().edit().putBoolean("bedrock", bedrock).apply();
        applyTheme(view);
    }

    private void applyTheme(View view) {
        int[] c = COLDZ_THEMES[coldzPrefs().getInt("theme", 0)];
        boolean bedrock = coldzPrefs().getBoolean("bedrock", false);
        int main = bedrock ? 0xFF4ADE80 : c[0];
        int dark = bedrock ? 0xFF166534 : c[1];
        float dp = getResources().getDisplayMetrics().density;
        view.setBackground(rounded(c[2], 0xFF05070D, 0));
        view.findViewById(R.id.hero).setBackground(rounded(dark, c[2], 24 * dp));
        ((TextView) view.findViewById(R.id.coldz_header)).setTextColor(main);
        ((TextView) view.findViewById(R.id.hero_title)).setText(bedrock ? "Bedrock Edition" : "Java Edition");
        ((TextView) view.findViewById(R.id.hero_subtitle)).setText(bedrock
                ? bedrockStatus() : "Pick your version and launch");
        view.findViewById(R.id.java_panel).setVisibility(bedrock ? View.GONE : View.VISIBLE);
        view.findViewById(R.id.java_bar).setVisibility(bedrock ? View.GONE : View.VISIBLE);
        view.findViewById(R.id.java_home).setVisibility(bedrock ? View.GONE : View.VISIBLE);
        view.findViewById(R.id.bedrock_panel).setVisibility(bedrock ? View.VISIBLE : View.GONE);
        for (int id : new int[]{R.id.nav_home, R.id.nav_mods, R.id.nav_tools}) {
            ((TextView) view.findViewById(id)).setTextColor(main);
        }
        view.findViewById(R.id.bedrock_button).setVisibility(bedrock ? View.VISIBLE : View.GONE);
        view.findViewById(R.id.tab_java).setBackground(bedrock
                ? rounded(0x18FFFFFF, 0x18FFFFFF, 30 * dp) : rounded(c[0], c[1], 30 * dp));
        view.findViewById(R.id.tab_bedrock).setBackground(bedrock
                ? rounded(main, dark, 30 * dp) : rounded(0x18FFFFFF, 0x18FFFFFF, 30 * dp));
        int[] ids = {R.id.mods_button, R.id.open_files_button, R.id.custom_control_button, R.id.install_jar_button,
                R.id.share_logs_button, R.id.fps_button, R.id.theme_button, R.id.server_button, R.id.import_button,
                R.id.update_button};
        for (int id : ids) {
            GradientDrawable card = rounded(0x22FFFFFF, 0x0AFFFFFF, 18 * dp);
            card.setStroke((int) dp, (main & 0x00FFFFFF) | 0x77000000);
            view.findViewById(id).setBackground(card);
        }
        view.findViewById(R.id.play_button).setBackground(rounded(c[0], c[1], 18 * dp));
        view.findViewById(R.id.bedrock_button).setBackground(rounded(main, dark, 18 * dp));
    }

    private GradientDrawable rounded(int from, int to, float radius) {
        GradientDrawable drawable = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{from, to});
        drawable.setCornerRadius(radius);
        return drawable;
    }

    private void showPage(View view, boolean tools) {
        view.findViewById(R.id.nav_home).setAlpha(tools ? 0.5f : 1f);
        view.findViewById(R.id.nav_tools).setAlpha(tools ? 1f : 0.5f);
        view.findViewById(R.id.page_home).setVisibility(tools ? View.GONE : View.VISIBLE);
        view.findViewById(R.id.page_tools).setVisibility(tools ? View.VISIBLE : View.GONE);
    }

    private String bedrockStatus() {
        try {
            return "Minecraft " + requireContext().getPackageManager()
                    .getPackageInfo("com.mojang.minecraftpe", 0).versionName + " installed";
        } catch (PackageManager.NameNotFoundException e) {
            return "Minecraft is not installed yet";
        }
    }

    private void addServer() {
        LinearLayout box = new LinearLayout(requireContext());
        box.setOrientation(LinearLayout.VERTICAL);
        EditText name = new EditText(requireContext());
        name.setHint("Server name");
        EditText address = new EditText(requireContext());
        address.setHint("Address");
        EditText port = new EditText(requireContext());
        port.setHint("Port");
        port.setText("19132");
        port.setInputType(InputType.TYPE_CLASS_NUMBER);
        box.addView(name);
        box.addView(address);
        box.addView(port);
        new AlertDialog.Builder(requireContext())
                .setTitle("Add Bedrock server")
                .setView(box)
                .setNegativeButton(android.R.string.cancel, null)
                .setPositiveButton("Add", (d, w) -> {
                    String host = address.getText().toString().trim();
                    String number = port.getText().toString().trim();
                    if (!host.matches("[A-Za-z0-9.-]+") || !number.matches("[0-9]{1,5}")) {
                        Toast.makeText(requireContext(), "Check the address and port", Toast.LENGTH_LONG).show();
                        return;
                    }
                    String label = name.getText().toString().trim();
                    if (label.isEmpty()) label = host;
                    openInMinecraft(new Intent(Intent.ACTION_VIEW, Uri.parse(
                            "minecraft://?addExternalServer=" + Uri.encode(label) + "|" + host + ":" + number)));
                })
                .show();
    }

    private final ActivityResultLauncher<String[]> importPack =
            registerForActivityResult(new ActivityResultContracts.OpenDocument(), uri -> {
                if (uri == null) return;
                Intent intent = new Intent(Intent.ACTION_VIEW);
                intent.setDataAndType(uri, "application/octet-stream");
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                openInMinecraft(intent);
            });

    private void openInMinecraft(Intent intent) {
        try {
            startActivity(intent.setPackage("com.mojang.minecraftpe"));
        } catch (ActivityNotFoundException e) {
            Toast.makeText(requireContext(), "Minecraft couldn't open that. Check it's installed, or open the file from your file manager.",
                    Toast.LENGTH_LONG).show();
        }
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
import android.widget.TextView;
import android.content.ActivityNotFoundException;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.text.InputType;
import android.widget.EditText;
import android.widget.LinearLayout;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
""")

# Replace the engine's name and logo with ColdZ (credits stay on the Tools page and in the licenses)
def rename(match):
    return ">" + re.sub(r"Amethyst|PojavLauncher|Pojav", "ColdZ", match.group(1)) + "<"

for xml in (main / "res").glob("values*/strings.xml"):
    xml.write_text(re.sub(r">([^<>]*)<", rename, xml.read_text()))
edit(main / "java/net/kdt/pojavlaunch/Tools.java", 'APP_NAME = "Amethyst"', 'APP_NAME = "ColdZ"')
(main / "res/drawable/ic_pojav_full.webp").unlink()
(main / "res/drawable/ic_pojav_full.xml").write_text((main / "res/drawable/coldz_icon.xml").read_text())

source = pathlib.Path(__file__).parent / "ColdZMods.java"
(fragment.parent / "ColdZMods.java").write_text(source.read_text())
print("ColdZ patch applied")
