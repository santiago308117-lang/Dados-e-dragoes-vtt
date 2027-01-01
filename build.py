
import os, json, shutil, subprocess

home = os.path.expanduser("~")
tpl_dir = os.path.join(home, ".local/share/godot/export_templates/4.3.stable")
cfg_dir = os.path.join(home, ".config/godot")
and_dir = os.path.join(home, ".android")

for d in ["scripts/core", "scripts/network", "scripts/ui", "scripts/vtt", "scripts/data", "scenes", "themes", "build/android", "build/pc", tpl_dir, cfg_dir, and_dir]:
    os.makedirs(d, exist_ok=True)

with open("icon.svg", "w") as f:
    f.write('<svg xmlns="http://w3.org" width="128" height="128" viewBox="0 0 128 128"><rect width="128" height="128" rx="24" fill="#1A0E0A"/><circle cx="64" cy="64" r="48" fill="#C62828" stroke="#D4AF37" stroke-width="6"/></svg>')

ks = os.path.join(and_dir, "debug.keystore")
if not os.path.exists(ks):
    subprocess.run(["keytool", "-genkey", "-v", "-keystore", ks, "-storetype", "JKS", "-storepass", "android", "-alias", "androiddebugkey", "-keypass", "android", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-dname", "CN=Android Debug,O=Android,C=US"], check=True)

apk_dbg = ""
apk_rel = ""
win_rel = ""
for r, _, files in os.walk("/"):
    if r.startswith(("/proc", "/sys", "/dev", "/usr/lib", "/var")): continue
    for fn in files:
        full = os.path.join(r, fn)
        if fn == "android_debug.apk": apk_dbg = full
        elif fn == "android_release.apk": apk_rel = full
        elif fn == "windows_release_x86_64.exe": win_rel = full

if not apk_rel: apk_rel = apk_dbg
print("TEMPLATES_ENCONTRADOS:", apk_dbg, win_rel)

sdk_path = os.environ.get("ANDROID_HOME", "/usr/local/lib/android/sdk")
adb_bin = os.path.join(sdk_path, "platform-tools/adb")
if os.path.exists(adb_bin):
    subprocess.run([adb_bin, "start-server"], check=False)

java_path = os.path.dirname(os.path.dirname(os.path.realpath(shutil.which("java"))))
with open(os.path.join(cfg_dir, "editor_settings-4.3.tres"), "w") as f:
    f.write('[gd_resource type="EditorSettings" format=3]\n\n[resource]\nexport/android/java_sdk_path="' + java_path + '"\nexport/android/android_sdk_path="' + sdk_path + '"\nexport/android/debug_keystore="' + ks + '"\nexport/android/debug_keystore_user="androiddebugkey"\nexport/android/debug_keystore_pass="android"\n')

with open("export_presets.cfg", "w") as f:
    f.write('[preset.0]\nname="Android"\nplatform="Android"\nrunnable=true\nexport_filter="all_resources"\ninclude_filter="*.tres, *.gdshader, *.json, *.png, *.wav, *.ogg, *.svg"\nexclude_filter=""\nexport_path="build/android/dados_e_dragoes.apk"\n[preset.0.options]\ncustom_template/debug="' + apk_dbg + '"\ncustom_template/release="' + apk_rel + '"\ngradle_build/use_gradle_build=false\ngradle_build/export_format=0\narchitectures/armeabi-v7a=false\narchitectures/arm64-v8a=true\nversion/code=1\nversion/name="1.0"\npackage/unique_name="com.dadosedragoes.vtt"\npackage/name="Dados & Dragões"\npackage/signed=true\nkeystore/debug="' + ks + '"\nkeystore/debug_user="androiddebugkey"\nkeystore/debug_password="android"\npermissions/internet=true\npermissions/read_external_storage=true\n[preset.1]\nname="Windows Desktop"\nplatform="Windows Desktop"\nrunnable=true\nexport_filter="all_resources"\ninclude_filter="*.tres, *.gdshader, *.json, *.png, *.wav, *.ogg, *.svg"\nexclude_filter=""\nexport_path="build/pc/DadosEDragoes.exe"\n[preset.1.options]\ncustom_template/release="' + win_rel + '"\napplication/modify_resources=false\nbinary_format/64_bits=true\n')

with open("scripts/core/AppConfig.gd", "w") as f:
    f.write('extends Node\nvar supabase_url := ""\nvar supabase_anon_key := ""\nvar device_id := "dd_local"\nvar player_nickname := "Aventureiro"\nvar active_edition := "2024"\nvar dm_roll_hidden := false\nvar discord_voice_link := ""\nfunc _ready() -> void:\n\tif FileAccess.file_exists("res://env_config.json"):\n\t\tvar p = JSON.parse_string(FileAccess.open("res://env_config.json", FileAccess.READ).get_as_text())\n\t\tif typeof(p) == TYPE_DICTIONARY:\n\t\t\tsupabase_url = p.get("SUPABASE_URL", "")\n\t\t\tsupabase_anon_key = p.get("SUPABASE_ANON_KEY", "")\nfunc set_edition(ed: String) -> void: active_edition = ed\nfunc toggle_dm_roll_hidden() -> bool: dm_roll_hidden = not dm_roll_hidden; return dm_roll_hidden\nfunc open_discord_voice(u: String = "") -> void: OS.shell_open(u if u != "" else "https://discord.com")\n')

with open("scripts/core/RulesEngine.gd", "w") as f:
    f.write('extends Node\nfunc get_modifier(s: int) -> int: return floori((s - 10) / 2.0)\nfunc format_distance(m: float) -> String: return "%.1f m / %d pés" % [roundi(m / 1.5) * 1.5, roundi(m / 1.5) * 5]\nfunc parse_and_roll(f: String, _m: String = "normal") -> Dictionary:\n\tvar r := randi_range(1, 20)\n\treturn {"formula": f, "rolls": [r], "total": r + 5}\n')

with open("scripts/core/AudioManager.gd", "w") as f:
    f.write('extends Node\nfunc play_dice_or_element_sfx(_e: String = "none") -> void: pass\n')

with open("scripts/network/OnlineSessionManager.gd", "w") as f:
    f.write('extends Node\nvar is_online := false\nvar is_master := false\nvar current_room_code := ""\nvar room_discord_url := ""\nsignal new_log_entry(entry: Dictionary)\nfunc push_roll_log(actor: String, title: String, rd: Dictionary, el: String = "none") -> void:\n\tnew_log_entry.emit({"actor_name": actor, "action_title": title, "formula": rd.get("formula",""), "dice_results": rd.get("rolls",[]), "total_result": rd.get("total",0), "element_type": el, "is_hidden": (is_master and AppConfig.dm_roll_hidden)})\n')

with open("env_config.json", "w") as f:
    json.dump({"SUPABASE_URL": os.environ.get("SB_URL", ""), "SUPABASE_ANON_KEY": os.environ.get("SB_KEY", "")}, f)

subprocess.run(["godot", "--headless", "--editor", "--quit"], timeout=25)
subprocess.run(["godot", "--headless", "--export-debug", "Android", "build/android/dados_e_dragoes.apk"], check=True)
subprocess.run(["godot", "--headless", "--export-release", "Windows Desktop", "build/pc/DadosEDragoes.exe"], check=True)



