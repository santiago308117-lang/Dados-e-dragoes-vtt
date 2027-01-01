
import os, json, shutil, zipfile, subprocess

home = os.path.expanduser("~")
tpl_dir = os.path.join(home, ".local/share/godot/export_templates/4.3.stable")
and_dir = os.path.join(home, ".android")

for d in ["scripts/core", "scripts/network", "scripts/ui", "scripts/vtt", "scripts/data", "scenes", "themes", "build/android", "build/pc", tpl_dir, and_dir]:
    os.makedirs(d, exist_ok=True)

with open("icon.svg", "w") as f:
    f.write('<svg xmlns="http://w3.org" width="128" height="128" viewBox="0 0 128 128"><rect width="128" height="128" rx="24" fill="#1A0E0A"/><circle cx="64" cy="64" r="48" fill="#C62828" stroke="#D4AF37" stroke-width="6"/></svg>')

ks = os.path.join(and_dir, "debug.keystore")
if not os.path.exists(ks):
    subprocess.run(["keytool", "-genkey", "-v", "-keystore", ks, "-storetype", "JKS", "-storepass", "android", "-alias", "androiddebugkey", "-keypass", "android", "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000", "-dname", "CN=Android Debug,O=Android,C=US"], check=True)

win_rel = os.path.join(tpl_dir, "windows_release_x86_64.exe")
apk_tpl = os.path.join(tpl_dir, "android_debug.apk")

with open("export_presets.cfg", "w") as f:
    f.write('[preset.0]\nname="Windows Desktop"\nplatform="Windows Desktop"\nrunnable=true\nexport_filter="all_resources"\ninclude_filter="*.tres, *.gdshader, *.json, *.png, *.wav, *.ogg, *.svg"\nexclude_filter=""\nexport_path="build/pc/DadosEDragoes.exe"\n[preset.0.options]\ncustom_template/release="' + win_rel + '"\napplication/modify_resources=false\nbinary_format/64_bits=true\n')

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

# 1. Exporta executável PC e pacote .pck universal do Godot 4
subprocess.run(["godot", "--headless", "--export-release", "Windows Desktop", "build/pc/DadosEDragoes.exe"], check=True)
subprocess.run(["godot", "--headless", "--export-pack", "Windows Desktop", "build/pc/DadosEDragoes.pck"], check=True)

# 2. Empacota o APK Android diretamente a partir do template oficial + assina com apksigner
unsigned_apk = "build/android/unsigned.apk"
final_apk = "build/android/dados_e_dragoes.apk"
shutil.copy2(apk_tpl, unsigned_apk)
with zipfile.ZipFile(unsigned_apk, "a", compression=zipfile.ZIP_STORED) as zf:
    zf.write("build/pc/DadosEDragoes.pck", "assets/main.pck")
    zf.writestr("assets/_cl_", "--main-pack\nres://main.pck\n")

sdk_path = os.environ.get("ANDROID_HOME", "/usr/local/lib/android/sdk")
apksigner = None
for r, _, files in os.walk(sdk_path):
    if "apksigner" in files:
        apksigner = os.path.join(r, "apksigner")
        break

if apksigner:
    subprocess.run([apksigner, "sign", "--ks", ks, "--ks-pass", "pass:android", "--ks-key-alias", "androiddebugkey", "--key-pass", "pass:android", "--out", final_apk, unsigned_apk], check=True)
    os.remove(unsigned_apk)
else:
    subprocess.run(["jarsigner", "-keystore", ks, "-storepass", "android", "-keypass", "android", unsigned_apk, "androiddebugkey"], check=True)
    os.rename(unsigned_apk, final_apk)
