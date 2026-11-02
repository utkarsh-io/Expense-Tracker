import sys, os, json

sys.path.append(r"c:\Users\utkar\Desktop\Expense-Tracker\scripts")
from generate_covers import covers

# Clean keys without .svg
clean_covers = {}
for k, v in covers.items():
    name = k.replace(".svg", "")
    # Single-line or clean formatting
    clean_covers[name] = v.strip().replace("\n", " ")

svg_json = json.dumps(clean_covers)

html_content = f"""<!DOCTYPE html>
<html>
<head>
<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  background: #F7F3ED;
  font-family: system-ui, -apple-system, sans-serif;
  color: #1a1209;
  padding: 24px;
}}
.cover-card {{
  background: #FFFFFF;
  border-radius: 20px;
  border: 1.5px solid #DDD5C8;
  overflow: hidden;
  box-shadow: 0 4px 16px rgba(0,0,0,0.04);
  transition: transform 0.15s, box-shadow 0.15s;
}}
.cover-card:hover {{
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(0,0,0,0.08);
}}
.cover-tag {{
  background: rgba(26,18,9,0.75);
  backdrop-filter: blur(8px);
  color: white;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
}}
.svg-container svg {{
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}}
</style>
</head>
<body>

<div style="max-width: 860px; margin: 0 auto; display: flex; flex-direction: column; gap: 24px;">

  <!-- Header -->
  <div style="display:flex; justify-content:space-between; align-items:flex-end; border-bottom: 1px solid #DDD5C8; padding-bottom: 16px;">
    <div>
      <span style="font-size: 11px; font-weight: 700; letter-spacing: .08em; color: #8C7B6A; text-transform: uppercase;">Hisab Design System</span>
      <h1 style="font-size: 26px; font-weight: 800; letter-spacing: -.03em; margin-top: 4px;">Automatic Group Cover Photos</h1>
    </div>
    <span style="background: #FFE9E5; color: #C0402A; font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 999px;">13 Curated Vector Presets</span>
  </div>

  <!-- Interactive Test Box -->
  <div style="background: #FFFFFF; border: 1.5px solid #DDD5C8; border-radius: 20px; padding: 20px; display: flex; flex-direction: column; gap: 14px;">
    <div style="font-size: 14px; font-weight: 700;">Try typing a group name to see real-time auto-detection:</div>
    <div style="display:flex; gap: 10px; align-items:center;">
      <input id="testInput" type="text" value="Bali escape" placeholder="e.g. Maple House, Weekend camping, Tokyo trip..."
        style="flex: 1; padding: 12px 16px; border-radius: 12px; border: 1.5px solid #DDD5C8; font-size: 14px; outline: none; background: #F7F3ED;"
        oninput="updatePreview(this.value)">
      <button onclick="pickRandom()" style="padding: 12px 18px; border-radius: 12px; background: #C0402A; color: white; font-weight: 600; font-size: 13px; border: none; cursor: pointer;">
        Random example
      </button>
    </div>

    <!-- Live Preview Card (Splitzy style) -->
    <div style="display: flex; gap: 20px; align-items: flex-start; margin-top: 10px; flex-wrap: wrap;">
      <div style="width: 320px;" class="cover-card">
        <div style="position: relative; width: 100%; height: 130px; overflow: hidden; background: #EADBCC;" class="svg-container" id="prevImg">
          <!-- Injected SVG -->
        </div>
        <div style="padding: 16px; display: flex; flex-direction: column; gap: 10px;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div>
              <div id="prevTitle" style="font-size: 17px; font-weight: 800; letter-spacing: -.02em;">Bali escape</div>
              <div style="font-size: 12px; color: #8C7B6A; margin-top: 2px;" id="prevMeta">6 members · Trip</div>
            </div>
            <span style="font-size: 16px; color: #8C7B6A;">↗</span>
          </div>
          <div style="display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #F0EBE3; padding-top: 10px;">
            <div>
              <div style="font-size: 11px; color: #8C7B6A; font-weight: 500;">You are owed</div>
              <div style="font-size: 16px; font-weight: 800; color: #1A7A4A;">+₹ 3,250.00</div>
            </div>
            <!-- Member avatar stack -->
            <div style="display: flex; margin-left: 6px;">
              <span style="width: 24px; height: 24px; border-radius: 50%; background: #C0402A; color: white; font-size: 10px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white;">JD</span>
              <span style="width: 24px; height: 24px; border-radius: 50%; background: #4F46E5; color: white; font-size: 10px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white; margin-left: -6px;">MK</span>
              <span style="width: 24px; height: 24px; border-radius: 50%; background: #1A1209; color: white; font-size: 10px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white; margin-left: -6px;">AL</span>
            </div>
          </div>
        </div>
      </div>

      <div style="flex: 1; min-width: 240px; display: flex; flex-direction: column; gap: 8px; justify-content: center; padding-top: 10px;">
        <div style="font-size: 12px; font-weight: 700; color: #8C7B6A; text-transform: uppercase;">Matched Keyword Rule:</div>
        <div id="ruleInfo" style="font-size: 13px; font-family: monospace; background: #F0EBE3; padding: 10px 14px; border-radius: 10px; color: #1a1209;">
          Matches "bali" → theme: beach
        </div>
        <div style="font-size: 12px; color: #8C7B6A; line-height: 1.5; margin-top: 4px;">
          ✓ Fully inlined vector graphics (100% self-contained)<br>
          ✓ Zero external network requests<br>
          ✓ Fully stored in your existing database column (<code style="font-size:11px;">icon_key</code>)<br>
          ✓ Instant rendering with zero lag
        </div>
      </div>
    </div>
  </div>

  <!-- All 13 presets grid -->
  <div>
    <h2 style="font-size: 18px; font-weight: 800; margin-bottom: 14px;">All 13 Curated Presets (Click any to test)</h2>
    <div id="presetGrid" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 14px;">
      <!-- Populated via script -->
    </div>
  </div>

</div>

<script>
const svgs = {svg_json};

const presets = [
  {{ key: 'beach', name: 'Beach & Coastal', emoji: '🏖️' }},
  {{ key: 'home', name: 'Flat & Living', emoji: '🏠' }},
  {{ key: 'food', name: 'Dining & Cafes', emoji: '🍜' }},
  {{ key: 'road_trip', name: 'Road Trip & Drive', emoji: '🚙' }},
  {{ key: 'camping', name: 'Camping & Outdoors', emoji: '🏕️' }},
  {{ key: 'city', name: 'City & Skyline', emoji: '🌇' }},
  {{ key: 'party', name: 'Party & Celebration', emoji: '🎉' }},
  {{ key: 'travel', name: 'Flights & Travel', emoji: '✈️' }},
  {{ key: 'wedding', name: 'Wedding & Gala', emoji: '💍' }},
  {{ key: 'work', name: 'Studio & Workspace', emoji: '💼' }},
  {{ key: 'sports', name: 'Sports & Fitness', emoji: '⚽' }},
  {{ key: 'shopping', name: 'Shopping & Gifts', emoji: '🛍️' }},
  {{ key: 'default', name: 'Minimalist Dunes', emoji: '👥' }},
];

function detect(text) {{
  text = text.toLowerCase();
  if (/\\b(beach|bali|goa|sea|ocean|resort|pool|island|coast|surf)\\b/.test(text)) return 'beach';
  if (/\\b(home|house|flat|apartment|apt|rent|room|flatmate|stay)\\b/.test(text)) return 'home';
  if (/\\b(food|dinner|lunch|brunch|cafe|restaurant|coffee|drinks|pizza)\\b/.test(text)) return 'food';
  if (/\\b(road|trip|drive|cab|car|highway|route|van)\\b/.test(text)) return 'road_trip';
  if (/\\b(camp|camping|hike|hiking|trek|mountain|forest|lake|cabin|trail)\\b/.test(text)) return 'camping';
  if (/\\b(city|tokyo|london|york|paris|berlin|skyline|downtown|metro)\\b/.test(text)) return 'city';
  if (/\\b(party|weekend|night|club|pub|birthday|bday|celebration)\\b/.test(text)) return 'party';
  if (/\\b(travel|tour|flight|vacation|holiday|euro|europe|japan)\\b/.test(text)) return 'travel';
  if (/\\b(wedding|marriage|reception|anniversary|bride|groom)\\b/.test(text)) return 'wedding';
  if (/\\b(work|office|studio|startup|project|client|team|hackathon)\\b/.test(text)) return 'work';
  if (/\\b(sport|sports|football|soccer|cricket|tennis|golf|gym|fitness)\\b/.test(text)) return 'sports';
  if (/\\b(shop|shopping|market|mall|gifts|haul|thrift)\\b/.test(text)) return 'shopping';
  const fallbacks = ['beach', 'home', 'travel', 'food', 'road_trip', 'camping', 'city', 'default'];
  const hash = [...text].reduce((s, c) => s + c.charCodeAt(0), 0);
  return fallbacks[hash % fallbacks.length];
}}

function updatePreview(val) {{
  const key = detect(val);
  const item = presets.find(p => p.key === key) || presets[0];
  const svgHtml = svgs[key] || svgs.default;
  document.getElementById('prevImg').innerHTML = svgHtml + `<div style="position: absolute; top: 10px; left: 12px;" class="cover-tag">${{item.emoji}} ${{item.name}}</div>`;
  document.getElementById('prevTitle').textContent = val.trim() || 'Untitled group';
  document.getElementById('ruleInfo').textContent = `Keyword match → "${{key}}" (${{item.name}})`;
}}

const samples = [
  'Maple House Apartment',
  'Weekend crew cocktails',
  'Sunday brunch club',
  'Leh Ladakh Road Trip',
  'Yosemite Camping',
  'Tokyo 2026 Getaway',
  'Startup Hackathon team',
  'Weekend football turf',
  'Sarah & John Wedding',
  'Goa Beach Villa'
];

function pickRandom() {{
  const chosen = samples[Math.floor(Math.random() * samples.length)];
  document.getElementById('testInput').value = chosen;
  updatePreview(chosen);
}}

// Render grid with embedded SVGs
document.getElementById('presetGrid').innerHTML = presets.map(p => `
  <div class="cover-card" style="cursor: pointer;" onclick="document.getElementById('testInput').value='${{p.name}}'; updatePreview('${{p.name}}')">
    <div style="height: 90px; overflow: hidden; background: #EDE7DB;" class="svg-container">
      ${{svgs[p.key] || ''}}
    </div>
    <div style="padding: 10px 12px; font-size: 12px; font-weight: 700; display: flex; align-items: center; gap: 6px;">
      <span>${{p.emoji}}</span>
      <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${{p.name}}</span>
    </div>
  </div>
`).join('');

// Initial render
updatePreview(document.getElementById('testInput').value);
</script>
</body>
</html>
"""

target_path = r"C:\Users\utkar\.gemini\antigravity\brain\5a7e273a-d136-4fdd-a792-d348a17bdaff\covers-showcase.html"
with open(target_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"Generated self-contained showcase at {target_path} ({len(html_content)} bytes)")
