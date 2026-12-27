package net.kdt.pojavlaunch.fragments;

import android.app.Activity;
import android.app.AlertDialog;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.TextView;
import android.widget.Toast;

import net.kdt.pojavlaunch.Tools;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** One-tap mod installs from Modrinth into the selected profile. */
final class ColdZMods {
    private static final String API = "https://api.modrinth.com/v2";

    private final Activity activity;
    private final File modsDir;
    private final String game;
    private final String loader;
    private final List<String> ids = new ArrayList<>();
    private ArrayAdapter<String> adapter;
    private TextView status;
    private int searchNumber;
    private boolean installing;

    static void open(Activity activity, File gameDir, String versionId) {
        String id = versionId == null ? "" : versionId.toLowerCase(Locale.ROOT);
        String loader = id.contains("neoforge") ? "neoforge" : id.contains("fabric") ? "fabric"
                : id.contains("quilt") ? "quilt" : id.contains("forge") ? "forge" : null;
        String game = loader == null ? null : gameVersion(versionId);
        if (game == null) {
            new AlertDialog.Builder(activity)
                    .setTitle("Pick a modded profile first")
                    .setMessage("Mods need Fabric, Quilt, Forge or NeoForge. Make a new profile, choose Fabric, select it, then tap Mods again.")
                    .setPositiveButton(android.R.string.ok, null)
                    .show();
            return;
        }
        new ColdZMods(activity, new File(gameDir, "mods"), game, loader).show();
    }

    /** The Minecraft version a loader profile is built on. */
    private static String gameVersion(String versionId) {
        try {
            String json = Tools.read(Tools.DIR_HOME_VERSION + "/" + versionId + "/" + versionId + ".json");
            String parent = new JSONObject(json).optString("inheritsFrom");
            if (!parent.isEmpty()) return parent;
        } catch (Exception ignored) {
            // Fall back to the profile name below
        }
        Matcher m = Pattern.compile("(?:fabric|quilt)-loader-[^-]+-(.+)$").matcher(versionId);
        if (m.find()) return m.group(1);
        m = Pattern.compile("^(\\d+\\.\\d+(?:\\.\\d+)?)-forge").matcher(versionId);
        return m.find() ? m.group(1) : null;
    }

    private ColdZMods(Activity activity, File modsDir, String game, String loader) {
        this.activity = activity;
        this.modsDir = modsDir;
        this.game = game;
        this.loader = loader;
    }

    private void show() {
        LinearLayout box = new LinearLayout(activity);
        box.setOrientation(LinearLayout.VERTICAL);
        EditText query = new EditText(activity);
        query.setHint("Search mods");
        query.setSingleLine();
        box.addView(query);
        Button search = new Button(activity);
        search.setText("Search");
        box.addView(search);
        status = new TextView(activity);
        status.setPadding(24, 8, 24, 8);
        box.addView(status);
        ListView list = new ListView(activity);
        adapter = new ArrayAdapter<>(activity, android.R.layout.simple_list_item_1);
        list.setAdapter(adapter);
        box.addView(list, new LinearLayout.LayoutParams(-1, 0, 1));

        search.setOnClickListener(v -> search(query.getText().toString()));
        list.setOnItemClickListener((parent, view, position, rowId) -> install(ids.get(position), adapter.getItem(position)));
        new AlertDialog.Builder(activity)
                .setTitle("Mods for " + game + " (" + loader + ")")
                .setView(box)
                .setNegativeButton("Close", null)
                .show();
        search("");
    }

    private void search(String text) {
        final int number = ++searchNumber;
        status.setText("Loading...");
        new Thread(() -> {
            try {
                String facets = "[[\"project_type:mod\"],[\"categories:" + loader + "\"],[\"versions:" + game + "\"]]";
                String url = API + "/search?limit=30&query=" + encode(text) + "&facets=" + encode(facets);
                JSONArray hits = new JSONObject(get(url)).getJSONArray("hits");
                List<String> foundIds = new ArrayList<>();
                List<String> labels = new ArrayList<>();
                for (int i = 0; i < hits.length(); i++) {
                    JSONObject hit = hits.getJSONObject(i);
                    foundIds.add(hit.getString("project_id"));
                    labels.add(hit.getString("title") + "\n" + hit.optString("description"));
                }
                activity.runOnUiThread(() -> {
                    if (number != searchNumber) return;
                    ids.clear();
                    ids.addAll(foundIds);
                    adapter.clear();
                    adapter.addAll(labels);
                    status.setText(labels.isEmpty() ? "No mods found" : "Tap a mod to install it");
                });
            } catch (Exception e) {
                activity.runOnUiThread(() -> status.setText("Search failed: " + e.getMessage()));
            }
        }).start();
    }

    private void install(String projectId, String label) {
        if (installing) return;
        installing = true;
        String name = label.split("\n")[0];
        status.setText("Installing " + name + "...");
        new Thread(() -> {
            String result;
            try {
                installProject(projectId, new HashSet<>());
                result = name + " installed";
            } catch (Exception e) {
                result = name + " failed: " + e.getMessage();
            }
            final String message = result;
            activity.runOnUiThread(() -> {
                installing = false;
                status.setText(message);
                Toast.makeText(activity, message, Toast.LENGTH_LONG).show();
            });
        }).start();
    }

    /** Installs the newest matching file, plus the mods it requires. */
    private void installProject(String projectId, Set<String> done) throws Exception {
        if (!done.add(projectId)) return;
        String url = API + "/project/" + encode(projectId) + "/version?loaders=" + encode("[\"" + loader + "\"]")
                + "&game_versions=" + encode("[\"" + game + "\"]");
        JSONArray versions = new JSONArray(get(url));
        if (versions.length() == 0) throw new IOException("no file for " + game + " " + loader);
        JSONObject version = versions.getJSONObject(0);

        JSONArray dependencies = version.getJSONArray("dependencies");
        for (int i = 0; i < dependencies.length(); i++) {
            JSONObject dependency = dependencies.getJSONObject(i);
            if ("required".equals(dependency.optString("dependency_type")) && !dependency.isNull("project_id")) {
                installProject(dependency.getString("project_id"), done);
            }
        }

        JSONArray files = version.getJSONArray("files");
        JSONObject file = files.getJSONObject(0);
        for (int i = 0; i < files.length(); i++) {
            if (files.getJSONObject(i).optBoolean("primary")) file = files.getJSONObject(i);
        }
        download(file);
    }

    private void download(JSONObject file) throws Exception {
        String name = new File(file.getString("filename")).getName();
        if (!name.endsWith(".jar")) throw new IOException("not a mod file");
        if (!modsDir.isDirectory() && !modsDir.mkdirs()) throw new IOException("can't create mods folder");
        File target = new File(modsDir, name);
        if (target.exists()) return;
        File part = new File(modsDir, name + ".part");
        MessageDigest sha1 = MessageDigest.getInstance("SHA-1");
        HttpURLConnection connection = connect(file.getString("url"));
        try (InputStream in = connection.getInputStream(); OutputStream out = new FileOutputStream(part)) {
            copy(in, out, sha1);
        } finally {
            connection.disconnect();
        }
        StringBuilder hash = new StringBuilder();
        for (byte b : sha1.digest()) hash.append(String.format(Locale.ROOT, "%02x", b & 0xff));
        if (!hash.toString().equals(file.getJSONObject("hashes").getString("sha1")) || !part.renameTo(target)) {
            part.delete();
            throw new IOException("download was damaged, try again");
        }
    }

    private static void copy(InputStream in, OutputStream out, MessageDigest digest) throws IOException {
        byte[] buffer = new byte[16384];
        int read;
        while ((read = in.read(buffer)) != -1) {
            out.write(buffer, 0, read);
            if (digest != null) digest.update(buffer, 0, read);
        }
    }

    private static HttpURLConnection connect(String url) throws IOException {
        if (!url.startsWith("https://")) throw new IOException("unsafe link");
        HttpURLConnection connection = (HttpURLConnection) new URL(url).openConnection();
        connection.setRequestProperty("User-Agent", "Farexalt1/coldz-launcher");
        connection.setConnectTimeout(15000);
        connection.setReadTimeout(30000);
        return connection;
    }

    private static String get(String url) throws IOException {
        HttpURLConnection connection = connect(url);
        try (InputStream in = connection.getInputStream()) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            copy(in, out, null);
            return out.toString("UTF-8");
        } finally {
            connection.disconnect();
        }
    }

    private static String encode(String value) throws IOException {
        return URLEncoder.encode(value, "UTF-8");
    }
}
