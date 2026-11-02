import sys, os, json

sys.path.append(r"c:\Users\utkar\Desktop\Expense-Tracker\scripts")
from generate_covers import covers

# Clean SVGs for embedding
clean_covers = {k.replace(".svg", ""): v.strip().replace("\n", " ") for k, v in covers.items()}
svg_json = json.dumps(clean_covers)

html = f"""<!DOCTYPE html>
<html>
<head>
<script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}

body {{
  background: #F7F3ED;
  font-family: system-ui, -apple-system, sans-serif;
  color: #1A1209;
  -webkit-font-smoothing: antialiased;
}}

/* ── Theme variables ── */
:root {{
  --bg: #F7F3ED;
  --bg-card: #FFFFFF;
  --border: #E5DDD0;
  --border-light: #F0EBE1;
  --text: #1A1209;
  --text-muted: #8C7B6A;
  --accent: #C0402A;
  --accent-light: #FFE9E5;
  --green: #1E824C;
  --green-light: #E8F6EF;
  --radius-card: 18px;
}}

.svg-cover svg {{
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}}

/* Scrollbar */
::-webkit-scrollbar {{ width: 5px; height: 5px; }}
::-webkit-scrollbar-track {{ background: transparent; }}
::-webkit-scrollbar-thumb {{ background: #DDD5C8; border-radius: 4px; }}

/* Navigation hover */
.nav-link {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 10px;
  color: #6E5F50;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
}}
.nav-link:hover {{
  background: #EFE8DC;
  color: #1A1209;
}}
.nav-link.active {{
  background: #FFFFFF;
  color: #1A1209;
  font-weight: 700;
  box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}}

/* Badges & Pills */
.balance-positive {{
  color: var(--green);
  background: var(--green-light);
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}}
.balance-negative {{
  color: #C0402A;
  background: #FFE9E5;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}}

/* View Mode Switcher */
.view-btn {{
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 600;
  border-radius: 8px;
  cursor: pointer;
  border: 1px solid var(--border);
  background: transparent;
  color: var(--text-muted);
  transition: all 0.15s;
}}
.view-btn.active {{
  background: var(--text);
  color: #F7F3ED;
  border-color: var(--text);
}}

/* Phone Shell */
.phone-container {{
  width: 380px;
  height: 780px;
  background: #F7F3ED;
  border-radius: 42px;
  border: 6px solid #1A1209;
  box-shadow: 0 25px 60px rgba(0,0,0,0.18), 0 0 0 1px rgba(0,0,0,0.05);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  position: relative;
  margin: 0 auto;
}}
.phone-notch {{
  width: 120px;
  height: 18px;
  background: #1A1209;
  border-radius: 0 0 14px 14px;
  margin: 0 auto;
  position: absolute;
  top: 0;
  left: 50%;
  transform: translateX(-50%);
  z-index: 50;
}}
.phone-content {{
  flex: 1;
  overflow-y: auto;
  padding: 24px 16px 80px;
}}
.phone-bottom-nav {{
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: rgba(255,255,255,0.92);
  backdrop-filter: blur(12px);
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-around;
  padding: 10px 16px 20px;
  z-index: 40;
}}
</style>
</head>
<body>

<!-- ──────────────────────────── TOP CONTROLS ──────────────────────────── -->
<div style="background: #EFE9DE; border-bottom: 1px solid var(--border); padding: 12px 24px; display: flex; align-items: center; justify-content: space-between; position: sticky; top: 0; z-index: 100; flex-wrap: wrap; gap: 10px;">
  <div style="display: flex; align-items: center; gap: 10px;">
    <div style="width: 28px; height: 28px; border-radius: 8px; background: #C0402A; color: white; font-weight: 900; font-size: 15px; display: flex; align-items: center; justify-content: center;">H</div>
    <span style="font-size: 17px; font-weight: 800; letter-spacing: -.03em;">hisab</span>
    <span style="background: #E5DDD0; color: #6E5F50; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 6px; margin-left: 6px;">Dashboard Concept</span>
  </div>

  <div style="display: flex; align-items: center; gap: 12px;">
    <span style="font-size: 12px; color: var(--text-muted); font-weight: 500;">Preview Mode:</span>
    <div style="display: flex; gap: 4px; background: #E5DDD0; padding: 3px; border-radius: 10px;">
      <button class="view-btn active" id="btn-desktop" onclick="setView('desktop')">💻 Desktop (Web)</button>
      <button class="view-btn" id="btn-mobile" onclick="setView('mobile')">📱 Mobile Device</button>
    </div>
  </div>
</div>

<!-- ──────────────────────────── DESKTOP VIEW ──────────────────────────── -->
<div id="desktop-view" style="display: flex; min-height: calc(100vh - 54px);">

  <!-- 1. LEFT SIDEBAR -->
  <aside style="width: 240px; background: #F0EAE0; border-right: 1px solid var(--border); padding: 20px 16px; display: flex; flex-direction: column; flex-shrink: 0;">
    
    <!-- Workspace selector -->
    <div style="display: flex; align-items: center; gap: 8px; padding: 6px 8px; margin-bottom: 20px; border-radius: 10px; cursor: pointer;">
      <div style="width: 28px; height: 28px; border-radius: 8px; background: #C0402A; color: white; font-weight: 900; font-size: 15px; display: flex; align-items: center; justify-content: center;">H</div>
      <div style="flex: 1; min-width: 0;">
        <div style="font-size: 14px; font-weight: 800; letter-spacing: -.02em;">hisab</div>
        <div style="font-size: 11px; color: var(--text-muted);">Personal workspace</div>
      </div>
    </div>

    <!-- Main Navigation -->
    <div style="display: flex; flex-direction: column; gap: 3px; margin-bottom: 24px;">
      <div class="nav-link active">
        <span>📊</span> <span>Overview</span>
      </div>
      <div class="nav-link">
        <span>🧾</span> <span>All expenses</span>
      </div>
      <div class="nav-link" style="justify-content: space-between;">
        <span style="display: flex; align-items: center; gap: 10px;"><span>👥</span> <span>My groups</span></span>
        <span style="background: #E5DDD0; font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 999px;">3</span>
      </div>
      <div class="nav-link">
        <span>⚖️</span> <span>Balances</span>
      </div>
      <div class="nav-link">
        <span>⚡</span> <span>Activity</span>
      </div>
    </div>

    <!-- Your Groups list -->
    <div style="margin-bottom: auto;">
      <div style="display: flex; justify-content: space-between; align-items: center; padding: 0 8px 8px;">
        <span style="font-size: 11px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: .06em;">Your groups</span>
        <span style="font-size: 16px; cursor: pointer; color: var(--text-muted);">+</span>
      </div>
      <div style="display: flex; flex-direction: column; gap: 2px;">
        <div class="nav-link" style="font-size: 12px;">
          <span style="width: 8px; height: 8px; border-radius: 50%; background: #E99C6A;"></span>
          <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Bali escape</span>
        </div>
        <div class="nav-link" style="font-size: 12px;">
          <span style="width: 8px; height: 8px; border-radius: 50%; background: #4D775E;"></span>
          <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Maple House</span>
        </div>
        <div class="nav-link" style="font-size: 12px;">
          <span style="width: 8px; height: 8px; border-radius: 50%; background: #6B4226;"></span>
          <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Weekend crew</span>
        </div>
      </div>
    </div>

    <!-- Invite promo card -->
    <div style="background: #FFFFFF; border: 1px solid var(--border); border-radius: 14px; padding: 14px; margin-bottom: 16px;">
      <div style="display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 700; margin-bottom: 4px;">
        <span>✨</span> Better together
      </div>
      <div style="font-size: 11px; color: var(--text-muted); line-height: 1.4; margin-bottom: 10px;">
        No awkward math with friends. Share instant invite link.
      </div>
      <a href="#" style="font-size: 11px; font-weight: 700; color: #C0402A; text-decoration: none;">Invite a friend →</a>
    </div>

    <!-- User footer -->
    <div style="border-top: 1px solid var(--border); padding-top: 14px; display: flex; align-items: center; gap: 10px;">
      <div style="width: 32px; height: 32px; border-radius: 50%; background: #1A1209; color: white; font-size: 11px; font-weight: 700; display: flex; align-items: center; justify-content: center;">
        UT
      </div>
      <div style="flex: 1; min-width: 0;">
        <div style="font-size: 13px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Utkarsh</div>
        <div style="font-size: 11px; color: var(--text-muted);">utkarsh@split.io</div>
      </div>
      <span style="font-size: 14px; color: var(--text-muted); cursor: pointer;">⚙️</span>
    </div>

  </aside>

  <!-- 2. MAIN CONTENT STAGE -->
  <main style="flex: 1; padding: 32px 36px; max-width: 1280px; overflow-y: auto;">

    <!-- Top Breadcrumb & Action bar -->
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 28px;">
      <div style="font-size: 12px; color: var(--text-muted); font-weight: 500;">
        My workspace &nbsp;/&nbsp; <span style="color: var(--text); font-weight: 700;">Overview</span>
      </div>
      <div style="display: flex; align-items: center; gap: 12px;">
        <!-- Search bar -->
        <div style="display: flex; align-items: center; gap: 8px; background: #FFFFFF; border: 1.5px solid var(--border); border-radius: 12px; padding: 7px 12px; font-size: 12px; color: var(--text-muted);">
          <span>🔍</span>
          <input type="text" placeholder="Search anything... ⌘K" style="border: none; background: transparent; outline: none; font-size: 12px; width: 140px; color: var(--text);">
        </div>
        <!-- Quick actions -->
        <button style="display: flex; align-items: center; gap: 6px; padding: 8px 14px; border-radius: 12px; border: 1.5px solid var(--border); background: #FFFFFF; font-size: 13px; font-weight: 600; cursor: pointer;">
          <span>⇄</span> Settle up
        </button>
        <button style="display: flex; align-items: center; gap: 6px; padding: 8px 16px; border-radius: 12px; border: none; background: #C0402A; color: white; font-size: 13px; font-weight: 700; cursor: pointer;">
          <span>+</span> Add expense
        </button>
      </div>
    </div>

    <!-- Greeting Section -->
    <div style="margin-bottom: 24px;">
      <h1 style="font-size: 32px; font-weight: 800; letter-spacing: -.03em; margin-bottom: 4px;">
        Good evening, Utkarsh <span style="color: #E99C6A;">✨</span>
      </h1>
      <p style="font-size: 14px; color: var(--text-muted);">Good times, shared fairly. Here is where you stand today.</p>
    </div>

    <!-- 3-COL GRID LAYOUT (Main 2 Cols + Right Widget Column) -->
    <div style="display: grid; grid-template-columns: 1.7fr 1fr; gap: 24px;">

      <!-- LEFT COLUMN (Metrics, Groups, Recent Expenses) -->
      <div style="display: flex; flex-direction: column; gap: 28px;">

        <!-- 3 Balance Summary Metric Cards -->
        <div style="display: grid; grid-template-columns: 1.2fr 1fr 1fr; gap: 14px;">

          <!-- 1. Total Balance Card (Warm Accent Card) -->
          <div style="background: #E8F6EF; border: 1.5px solid #C4E9D5; border-radius: 18px; padding: 20px; display: flex; flex-direction: column; justify-content: space-between;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
              <span style="font-size: 12px; font-weight: 600; color: #2A6B48;">Your total balance</span>
              <span style="font-size: 16px;">💳</span>
            </div>
            <div style="margin: 12px 0 8px;">
              <div style="font-size: 30px; font-weight: 900; letter-spacing: -.03em; color: #155734;">+₹ 23,450.00</div>
            </div>
            <div style="display: flex; align-items: center; gap: 6px; font-size: 11px; font-weight: 600; color: #1E824C;">
              <span>✓</span> Looking good! You're owed overall.
            </div>
          </div>

          <!-- 2. You are owed -->
          <div style="background: #FFFFFF; border: 1.5px solid var(--border); border-radius: 18px; padding: 20px; display: flex; flex-direction: column; justify-content: space-between;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
              <span style="font-size: 12px; font-weight: 600; color: var(--text-muted);">You are owed</span>
              <span style="color: #1E824C; font-size: 14px;">↙</span>
            </div>
            <div style="margin: 12px 0 8px;">
              <div style="font-size: 26px; font-weight: 800; letter-spacing: -.02em;">₹ 34,700.00</div>
            </div>
            <div style="font-size: 11px; color: var(--text-muted);">Across 3 friends in 2 groups</div>
          </div>

          <!-- 3. You owe -->
          <div style="background: #FFFFFF; border: 1.5px solid var(--border); border-radius: 18px; padding: 20px; display: flex; flex-direction: column; justify-content: space-between;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
              <span style="font-size: 12px; font-weight: 600; color: var(--text-muted);">You owe</span>
              <span style="color: #C0402A; font-size: 14px;">↗</span>
            </div>
            <div style="margin: 12px 0 8px;">
              <div style="font-size: 26px; font-weight: 800; letter-spacing: -.02em;">₹ 11,250.00</div>
            </div>
            <div style="font-size: 11px; color: var(--text-muted);">To 2 friends in 1 group</div>
          </div>

        </div>

        <!-- Your Groups Section -->
        <div>
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;">
            <h2 style="font-size: 18px; font-weight: 800; letter-spacing: -.02em;">Your groups</h2>
            <a href="#" style="font-size: 12px; font-weight: 700; color: #C0402A; text-decoration: none;">View all groups ↗</a>
          </div>

          <!-- 3 Group Cards with SVG covers -->
          <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px;">

            <!-- Bali escape -->
            <div class="cover-card" style="cursor: pointer;">
              <div style="height: 110px; overflow: hidden; position: relative;" class="svg-cover" id="card-beach"></div>
              <div style="padding: 14px; display: flex; flex-direction: column; gap: 8px;">
                <div style="display: flex; justify-content: space-between;">
                  <div>
                    <div style="font-size: 15px; font-weight: 800; letter-spacing: -.02em;">Bali escape</div>
                    <div style="font-size: 11px; color: var(--text-muted); margin-top: 1px;">6 members · Trip</div>
                  </div>
                  <span style="font-size: 13px; color: var(--text-muted);">↗</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end; padding-top: 6px; border-top: 1px solid var(--border-light);">
                  <div>
                    <div style="font-size: 10px; color: var(--text-muted);">You are owed</div>
                    <div style="font-size: 15px; font-weight: 800; color: #1E824C;">+₹ 26,450</div>
                  </div>
                  <div style="display: flex;">
                    <span style="width: 22px; height: 22px; border-radius: 50%; background: #C0402A; color: white; font-size: 9px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white;">UT</span>
                    <span style="width: 22px; height: 22px; border-radius: 50%; background: #4F46E5; color: white; font-size: 9px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white; margin-left: -5px;">MK</span>
                    <span style="width: 22px; height: 22px; border-radius: 50%; background: #1A1209; color: white; font-size: 9px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white; margin-left: -5px;">AL</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- Maple House -->
            <div class="cover-card" style="cursor: pointer;">
              <div style="height: 110px; overflow: hidden; position: relative;" class="svg-cover" id="card-home"></div>
              <div style="padding: 14px; display: flex; flex-direction: column; gap: 8px;">
                <div style="display: flex; justify-content: space-between;">
                  <div>
                    <div style="font-size: 15px; font-weight: 800; letter-spacing: -.02em;">Maple House</div>
                    <div style="font-size: 11px; color: var(--text-muted); margin-top: 1px;">3 members · Home</div>
                  </div>
                  <span style="font-size: 13px; color: var(--text-muted);">↗</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end; padding-top: 6px; border-top: 1px solid var(--border-light);">
                  <div>
                    <div style="font-size: 10px; color: var(--text-muted);">You are owed</div>
                    <div style="font-size: 15px; font-weight: 800; color: #1E824C;">+₹ 8,250</div>
                  </div>
                  <div style="display: flex;">
                    <span style="width: 22px; height: 22px; border-radius: 50%; background: #C0402A; color: white; font-size: 9px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white;">UT</span>
                    <span style="width: 22px; height: 22px; border-radius: 50%; background: #E99C6A; color: white; font-size: 9px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white; margin-left: -5px;">SR</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- Weekend crew -->
            <div class="cover-card" style="cursor: pointer;">
              <div style="height: 110px; overflow: hidden; position: relative;" class="svg-cover" id="card-food"></div>
              <div style="padding: 14px; display: flex; flex-direction: column; gap: 8px;">
                <div style="display: flex; justify-content: space-between;">
                  <div>
                    <div style="font-size: 15px; font-weight: 800; letter-spacing: -.02em;">Weekend crew</div>
                    <div style="font-size: 11px; color: var(--text-muted); margin-top: 1px;">4 members · Friends</div>
                  </div>
                  <span style="font-size: 13px; color: var(--text-muted);">↗</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: flex-end; padding-top: 6px; border-top: 1px solid var(--border-light);">
                  <div>
                    <div style="font-size: 10px; color: var(--text-muted);">You owe</div>
                    <div style="font-size: 15px; font-weight: 800; color: #C0402A;">-₹ 11,250</div>
                  </div>
                  <div style="display: flex;">
                    <span style="width: 22px; height: 22px; border-radius: 50%; background: #4D775E; color: white; font-size: 9px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white;">NL</span>
                    <span style="width: 22px; height: 22px; border-radius: 50%; background: #1A1209; color: white; font-size: 9px; font-weight: 800; display: inline-flex; align-items: center; justify-content: center; border: 2px solid white; margin-left: -5px;">LC</span>
                  </div>
                </div>
              </div>
            </div>

          </div>
        </div>

        <!-- Recent Expenses Section -->
        <div style="background: #FFFFFF; border: 1.5px solid var(--border); border-radius: 20px; padding: 20px;">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
            <div style="display: flex; gap: 6px; background: #F7F3ED; padding: 3px; border-radius: 10px;">
              <button style="padding: 5px 12px; font-size: 12px; font-weight: 700; border-radius: 8px; border: none; background: #FFFFFF; color: #1A1209; cursor: pointer; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">All expenses</button>
              <button style="padding: 5px 12px; font-size: 12px; font-weight: 500; border-radius: 8px; border: none; background: transparent; color: var(--text-muted); cursor: pointer;">Paid by you</button>
            </div>
            <div style="display: flex; gap: 10px; align-items: center;">
              <button style="display: flex; align-items: center; gap: 6px; padding: 6px 12px; border-radius: 8px; border: 1px solid var(--border); background: transparent; font-size: 12px; font-weight: 600; cursor: pointer;">
                <span>⚙️</span> Filter
              </button>
              <a href="#" style="font-size: 12px; font-weight: 700; color: #C0402A; text-decoration: none;">View all ↗</a>
            </div>
          </div>

          <!-- Expense List Table -->
          <div style="display: flex; flex-direction: column;">
            
            <!-- Row 1 -->
            <div style="display: grid; grid-template-columns: 2.2fr 1.2fr 1fr 1fr 20px; align-items: center; padding: 12px 0; border-bottom: 1px solid var(--border-light);">
              <div style="display: flex; align-items: center; gap: 12px;">
                <div style="width: 36px; height: 36px; border-radius: 10px; background: #FFE9E5; color: #C0402A; font-size: 16px; display: flex; align-items: center; justify-content: center;">🍽️</div>
                <div>
                  <div style="font-size: 14px; font-weight: 700;">Dinner at La Brisa</div>
                  <div style="font-size: 11px; color: var(--text-muted);">Today · You paid</div>
                </div>
              </div>
              <div style="font-size: 12px; color: #6E5F50; font-weight: 500;">Bali escape</div>
              <div style="font-size: 14px; font-weight: 800;">₹ 15,400.00</div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #1E824C;">+₹ 11,550.00</div>
                <div style="font-size: 10px; color: var(--text-muted);">you lent</div>
              </div>
              <div style="text-align: right; color: var(--text-muted); cursor: pointer;">⋮</div>
            </div>

            <!-- Row 2 -->
            <div style="display: grid; grid-template-columns: 2.2fr 1.2fr 1fr 1fr 20px; align-items: center; padding: 12px 0; border-bottom: 1px solid var(--border-light);">
              <div style="display: flex; align-items: center; gap: 12px;">
                <div style="width: 36px; height: 36px; border-radius: 10px; background: #E8F6EF; color: #1E824C; font-size: 16px; display: flex; align-items: center; justify-content: center;">🧺</div>
                <div>
                  <div style="font-size: 14px; font-weight: 700;">Monthly groceries</div>
                  <div style="font-size: 11px; color: var(--text-muted);">Yesterday · You paid</div>
                </div>
              </div>
              <div style="font-size: 12px; color: #6E5F50; font-weight: 500;">Maple House</div>
              <div style="font-size: 14px; font-weight: 800;">₹ 6,900.00</div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #1E824C;">+₹ 4,600.00</div>
                <div style="font-size: 10px; color: var(--text-muted);">you lent</div>
              </div>
              <div style="text-align: right; color: var(--text-muted); cursor: pointer;">⋮</div>
            </div>

            <!-- Row 3 -->
            <div style="display: grid; grid-template-columns: 2.2fr 1.2fr 1fr 1fr 20px; align-items: center; padding: 12px 0; border-bottom: 1px solid var(--border-light);">
              <div style="display: flex; align-items: center; gap: 12px;">
                <div style="width: 36px; height: 36px; border-radius: 10px; background: #FFF3D6; color: #B07812; font-size: 16px; display: flex; align-items: center; justify-content: center;">☕</div>
                <div>
                  <div style="font-size: 14px; font-weight: 700;">Sunday brunch</div>
                  <div style="font-size: 11px; color: var(--text-muted);">Oct 30 · Nina paid</div>
                </div>
              </div>
              <div style="font-size: 12px; color: #6E5F50; font-weight: 500;">Weekend crew</div>
              <div style="font-size: 14px; font-weight: 800;">₹ 4,800.00</div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #C0402A;">-₹ 1,200.00</div>
                <div style="font-size: 10px; color: var(--text-muted);">you borrowed</div>
              </div>
              <div style="text-align: right; color: var(--text-muted); cursor: pointer;">⋮</div>
            </div>

            <!-- Row 4 -->
            <div style="display: grid; grid-template-columns: 2.2fr 1.2fr 1fr 1fr 20px; align-items: center; padding: 12px 0;">
              <div style="display: flex; align-items: center; gap: 12px;">
                <div style="width: 36px; height: 36px; border-radius: 10px; background: #EDE7FF; color: #5B3FB8; font-size: 16px; display: flex; align-items: center; justify-content: center;">🚙</div>
                <div>
                  <div style="font-size: 14px; font-weight: 700;">Airport taxi & transfers</div>
                  <div style="font-size: 11px; color: var(--text-muted);">Oct 28 · Leo paid</div>
                </div>
              </div>
              <div style="font-size: 12px; color: #6E5F50; font-weight: 500;">Weekend crew</div>
              <div style="font-size: 14px; font-weight: 800;">₹ 3,600.00</div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #C0402A;">-₹ 900.00</div>
                <div style="font-size: 10px; color: var(--text-muted);">you borrowed</div>
              </div>
              <div style="text-align: right; color: var(--text-muted); cursor: pointer;">⋮</div>
            </div>

          </div>
        </div>

      </div>

      <!-- RIGHT WIDGET COLUMN (Spending breakdown Donut + Who owes who) -->
      <div style="display: flex; flex-direction: column; gap: 24px;">

        <!-- Widget 1: Spending Breakdown Donut -->
        <div style="background: #FFFFFF; border: 1.5px solid var(--border); border-radius: 20px; padding: 22px;">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
            <div>
              <h3 style="font-size: 16px; font-weight: 800; letter-spacing: -.02em;">Spending breakdown</h3>
              <div style="font-size: 11px; color: var(--text-muted); margin-top: 2px;">Your spending this month</div>
            </div>
            <span style="font-size: 12px; color: var(--text-muted); cursor: pointer;">October ▾</span>
          </div>

          <div style="font-size: 28px; font-weight: 900; letter-spacing: -.03em; margin-bottom: 16px;">
            ₹ 48,250.00
          </div>

          <!-- Donut Graphic + Legend -->
          <div style="display: flex; align-items: center; gap: 20px; margin-bottom: 16px;">
            <!-- SVG Donut Chart -->
            <div style="position: relative; width: 110px; height: 110px; flex-shrink: 0;">
              <svg width="110" height="110" viewBox="0 0 110 110">
                <circle cx="55" cy="55" r="42" fill="none" stroke="#F0EAE0" stroke-width="14"/>
                <!-- Food (45%) -->
                <circle cx="55" cy="55" r="42" fill="none" stroke="#C0402A" stroke-width="14"
                  stroke-dasharray="118 264" stroke-dashoffset="0" transform="rotate(-90 55 55)"/>
                <!-- Stays (30%) -->
                <circle cx="55" cy="55" r="42" fill="none" stroke="#1E824C" stroke-width="14"
                  stroke-dasharray="79 264" stroke-dashoffset="-118" transform="rotate(-90 55 55)"/>
                <!-- Transport (15%) -->
                <circle cx="55" cy="55" r="42" fill="none" stroke="#4F46E5" stroke-width="14"
                  stroke-dasharray="40 264" stroke-dashoffset="-197" transform="rotate(-90 55 55)"/>
                <!-- Other (10%) -->
                <circle cx="55" cy="55" r="42" fill="none" stroke="#D3A982" stroke-width="14"
                  stroke-dasharray="27 264" stroke-dashoffset="-237" transform="rotate(-90 55 55)"/>
              </svg>
              <div style="position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;">
                <span style="font-size: 16px; font-weight: 900;">24</span>
                <span style="font-size: 9px; color: var(--text-muted); text-transform: uppercase;">items</span>
              </div>
            </div>

            <!-- Legend List -->
            <div style="flex: 1; display: flex; flex-direction: column; gap: 6px; font-size: 12px;">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="display: flex; align-items: center; gap: 6px;"><i style="width: 8px; height: 8px; border-radius: 50%; background: #C0402A; display: inline-block;"></i> Food & drinks</span>
                <span style="font-weight: 700;">45%</span>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="display: flex; align-items: center; gap: 6px;"><i style="width: 8px; height: 8px; border-radius: 50%; background: #1E824C; display: inline-block;"></i> Stays</span>
                <span style="font-weight: 700;">30%</span>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="display: flex; align-items: center; gap: 6px;"><i style="width: 8px; height: 8px; border-radius: 50%; background: #4F46E5; display: inline-block;"></i> Transport</span>
                <span style="font-weight: 700;">15%</span>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="display: flex; align-items: center; gap: 6px;"><i style="width: 8px; height: 8px; border-radius: 50%; background: #D3A982; display: inline-block;"></i> Other</span>
                <span style="font-weight: 700;">10%</span>
              </div>
            </div>
          </div>

          <div style="background: #F7F3ED; border-radius: 12px; padding: 10px 12px; font-size: 11px; color: var(--text-muted); display: flex; align-items: center; gap: 6px;">
            <span style="color: #1E824C; font-weight: 800;">↘ 12% less</span> than last month. Nice!
          </div>
        </div>

        <!-- Widget 2: Who Owes Who -->
        <div style="background: #FFFFFF; border: 1.5px solid var(--border); border-radius: 20px; padding: 22px;">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
            <h3 style="font-size: 16px; font-weight: 800; letter-spacing: -.02em;">Who owes who</h3>
            <span style="background: #F0EAE0; font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 999px;">5 friends</span>
          </div>

          <div style="display: flex; flex-direction: column; gap: 12px; margin-bottom: 18px;">
            
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 32px; height: 32px; border-radius: 50%; background: #4F46E5; color: white; font-size: 11px; font-weight: 800; display: flex; align-items: center; justify-content: center;">MK</div>
                <div>
                  <div style="font-size: 13px; font-weight: 700;">Maya Kim</div>
                  <div style="font-size: 10px; color: var(--text-muted);">Bali escape</div>
                </div>
              </div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #1E824C;">₹ 14,200</div>
                <div style="font-size: 10px; color: var(--text-muted);">owes you</div>
              </div>
            </div>

            <div style="display: flex; justify-content: space-between; align-items: center;">
              <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 32px; height: 32px; border-radius: 50%; background: #1A1209; color: white; font-size: 11px; font-weight: 800; display: flex; align-items: center; justify-content: center;">AL</div>
                <div>
                  <div style="font-size: 13px; font-weight: 700;">Alex Lee</div>
                  <div style="font-size: 10px; color: var(--text-muted);">Bali escape</div>
                </div>
              </div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #1E824C;">₹ 12,250</div>
                <div style="font-size: 10px; color: var(--text-muted);">owes you</div>
              </div>
            </div>

            <div style="display: flex; justify-content: space-between; align-items: center;">
              <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 32px; height: 32px; border-radius: 50%; background: #E99C6A; color: white; font-size: 11px; font-weight: 800; display: flex; align-items: center; justify-content: center;">SR</div>
                <div>
                  <div style="font-size: 13px; font-weight: 700;">Sam Rivera</div>
                  <div style="font-size: 10px; color: var(--text-muted);">Maple House</div>
                </div>
              </div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #1E824C;">₹ 8,250</div>
                <div style="font-size: 10px; color: var(--text-muted);">owes you</div>
              </div>
            </div>

            <div style="display: flex; justify-content: space-between; align-items: center;">
              <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 32px; height: 32px; border-radius: 50%; background: #4D775E; color: white; font-size: 11px; font-weight: 800; display: flex; align-items: center; justify-content: center;">NL</div>
                <div>
                  <div style="font-size: 13px; font-weight: 700;">Nina Lopez</div>
                  <div style="font-size: 10px; color: var(--text-muted);">Weekend crew</div>
                </div>
              </div>
              <div style="text-align: right;">
                <div style="font-size: 13px; font-weight: 800; color: #C0402A;">₹ 8,500</div>
                <div style="font-size: 10px; color: var(--text-muted);">you owe</div>
              </div>
            </div>

          </div>

          <button style="width: 100%; padding: 11px; border-radius: 12px; background: #F0EAE0; border: none; font-size: 13px; font-weight: 700; color: #1A1209; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px;">
            <span>⇄</span> Settle a balance
          </button>
        </div>

      </div>

    </div>

  </main>

</div>

<!-- ──────────────────────────── MOBILE VIEW (LIVE PHONE FRAME) ──────────────────────────── -->
<div id="mobile-view" style="display: none; padding: 24px; justify-content: center;">

  <div class="phone-container">
    <div class="phone-notch"></div>

    <!-- Phone Scrollable Body -->
    <div class="phone-content">

      <!-- Mobile Top Bar -->
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; padding-top: 6px;">
        <div style="display: flex; align-items: center; gap: 8px;">
          <div style="width: 26px; height: 26px; border-radius: 8px; background: #C0402A; color: white; font-weight: 900; font-size: 14px; display: flex; align-items: center; justify-content: center;">H</div>
          <span style="font-size: 18px; font-weight: 800; letter-spacing: -.03em;">hisab</span>
        </div>
        <div style="display: flex; align-items: center; gap: 10px;">
          <span style="font-size: 16px; cursor: pointer;">🔍</span>
          <div style="width: 28px; height: 28px; border-radius: 50%; background: #1A1209; color: white; font-size: 10px; font-weight: 800; display: flex; align-items: center; justify-content: center;">UT</div>
        </div>
      </div>

      <!-- Greeting -->
      <div style="margin-bottom: 16px;">
        <h2 style="font-size: 24px; font-weight: 800; letter-spacing: -.03em;">Good evening, Utkarsh</h2>
        <p style="font-size: 12px; color: var(--text-muted);">Here's your balance breakdown.</p>
      </div>

      <!-- Mobile Balance Card (Swipeable or Stacked) -->
      <div style="background: #E8F6EF; border: 1.5px solid #C4E9D5; border-radius: 18px; padding: 16px; margin-bottom: 16px;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-size: 11px; font-weight: 600; color: #2A6B48;">Total Balance</span>
          <span style="font-size: 10px; font-weight: 700; color: #1E824C; background: #D2F0E0; padding: 2px 8px; border-radius: 999px;">✓ Owed overall</span>
        </div>
        <div style="font-size: 26px; font-weight: 900; letter-spacing: -.03em; color: #155734; margin: 6px 0;">+₹ 23,450.00</div>
        <div style="display: flex; gap: 16px; font-size: 11px; color: #2A6B48; border-top: 1px solid rgba(0,0,0,0.06); padding-top: 8px;">
          <div>You are owed: <b>₹ 34,700</b></div>
          <div>You owe: <b style="color: #C0402A;">₹ 11,250</b></div>
        </div>
      </div>

      <!-- Quick Action Buttons on Mobile -->
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 22px;">
        <button style="padding: 12px; border-radius: 14px; background: #C0402A; color: white; font-size: 13px; font-weight: 700; border: none; display: flex; align-items: center; justify-content: center; gap: 6px;">
          <span>+</span> Add expense
        </button>
        <button style="padding: 12px; border-radius: 14px; background: #FFFFFF; border: 1.5px solid var(--border); font-size: 13px; font-weight: 700; display: flex; align-items: center; justify-content: center; gap: 6px;">
          <span>⇄</span> Settle up
        </button>
      </div>

      <!-- Mobile Groups Horizontal Scroll -->
      <div style="margin-bottom: 22px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
          <h3 style="font-size: 15px; font-weight: 800;">Your groups</h3>
          <span style="font-size: 11px; font-weight: 700; color: #C0402A;">View all</span>
        </div>
        
        <div style="display: flex; gap: 12px; overflow-x: auto; padding-bottom: 6px;">
          
          <div style="width: 170px; flex-shrink: 0;" class="cover-card">
            <div style="height: 75px; overflow: hidden;" class="svg-cover" id="mcard-beach"></div>
            <div style="padding: 10px;">
              <div style="font-size: 13px; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Bali escape</div>
              <div style="font-size: 10px; color: var(--text-muted);">6 members</div>
              <div style="font-size: 13px; font-weight: 800; color: #1E824C; margin-top: 4px;">+₹ 26,450</div>
            </div>
          </div>

          <div style="width: 170px; flex-shrink: 0;" class="cover-card">
            <div style="height: 75px; overflow: hidden;" class="svg-cover" id="mcard-home"></div>
            <div style="padding: 10px;">
              <div style="font-size: 13px; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Maple House</div>
              <div style="font-size: 10px; color: var(--text-muted);">3 members</div>
              <div style="font-size: 13px; font-weight: 800; color: #1E824C; margin-top: 4px;">+₹ 8,250</div>
            </div>
          </div>

          <div style="width: 170px; flex-shrink: 0;" class="cover-card">
            <div style="height: 75px; overflow: hidden;" class="svg-cover" id="mcard-food"></div>
            <div style="padding: 10px;">
              <div style="font-size: 13px; font-weight: 800; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">Weekend crew</div>
              <div style="font-size: 10px; color: var(--text-muted);">4 members</div>
              <div style="font-size: 13px; font-weight: 800; color: #C0402A; margin-top: 4px;">-₹ 11,250</div>
            </div>
          </div>

        </div>
      </div>

      <!-- Mobile Recent Transactions -->
      <div style="background: #FFFFFF; border: 1.5px solid var(--border); border-radius: 18px; padding: 16px; margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
          <h3 style="font-size: 14px; font-weight: 800;">Recent activity</h3>
          <span style="font-size: 11px; font-weight: 700; color: #C0402A;">See all</span>
        </div>

        <div style="display: flex; flex-direction: column; gap: 12px;">
          
          <div style="display: flex; justify-content: space-between; align-items: center;">
            <div style="display: flex; align-items: center; gap: 10px;">
              <div style="width: 32px; height: 32px; border-radius: 8px; background: #FFE9E5; color: #C0402A; font-size: 14px; display: flex; align-items: center; justify-content: center;">🍽️</div>
              <div>
                <div style="font-size: 12px; font-weight: 700;">Dinner at La Brisa</div>
                <div style="font-size: 10px; color: var(--text-muted);">Bali escape · You paid</div>
              </div>
            </div>
            <div style="text-align: right;">
              <div style="font-size: 12px; font-weight: 800; color: #1E824C;">+₹ 11,550</div>
            </div>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center;">
            <div style="display: flex; align-items: center; gap: 10px;">
              <div style="width: 32px; height: 32px; border-radius: 8px; background: #E8F6EF; color: #1E824C; font-size: 14px; display: flex; align-items: center; justify-content: center;">🧺</div>
              <div>
                <div style="font-size: 12px; font-weight: 700;">Monthly groceries</div>
                <div style="font-size: 10px; color: var(--text-muted);">Maple House · You paid</div>
              </div>
            </div>
            <div style="text-align: right;">
              <div style="font-size: 12px; font-weight: 800; color: #1E824C;">+₹ 4,600</div>
            </div>
          </div>

          <div style="display: flex; justify-content: space-between; align-items: center;">
            <div style="display: flex; align-items: center; gap: 10px;">
              <div style="width: 32px; height: 32px; border-radius: 8px; background: #FFF3D6; color: #B07812; font-size: 14px; display: flex; align-items: center; justify-content: center;">☕</div>
              <div>
                <div style="font-size: 12px; font-weight: 700;">Sunday brunch</div>
                <div style="font-size: 10px; color: var(--text-muted);">Weekend crew · Nina paid</div>
              </div>
            </div>
            <div style="text-align: right;">
              <div style="font-size: 12px; font-weight: 800; color: #C0402A;">-₹ 1,200</div>
            </div>
          </div>

        </div>
      </div>

    </div>

    <!-- Phone Bottom Navigation Bar -->
    <div class="phone-bottom-nav">
      <div style="display: flex; flex-direction: column; align-items: center; gap: 3px; color: #C0402A; font-size: 10px; font-weight: 700;">
        <span style="font-size: 16px;">📊</span>
        <span>Overview</span>
      </div>
      <div style="display: flex; flex-direction: column; align-items: center; gap: 3px; color: var(--text-muted); font-size: 10px; font-weight: 500;">
        <span style="font-size: 16px;">👥</span>
        <span>Groups</span>
      </div>
      <div style="display: flex; flex-direction: column; align-items: center; gap: 3px; color: var(--text-muted); font-size: 10px; font-weight: 500;">
        <span style="font-size: 16px;">⚡</span>
        <span>Activity</span>
      </div>
      <div style="display: flex; flex-direction: column; align-items: center; gap: 3px; color: var(--text-muted); font-size: 10px; font-weight: 500;">
        <span style="font-size: 16px;">👤</span>
        <span>Profile</span>
      </div>
    </div>

  </div>

</div>

<script>
const svgs = {svg_json};

function setView(v) {{
  document.getElementById('desktop-view').style.display = v === 'desktop' ? 'flex' : 'none';
  document.getElementById('mobile-view').style.display  = v === 'mobile'  ? 'flex' : 'none';
  document.getElementById('btn-desktop').classList.toggle('active', v === 'desktop');
  document.getElementById('btn-mobile').classList.toggle('active', v === 'mobile');
}}

// Inject SVGs into desktop and mobile card banners
document.getElementById('card-beach').innerHTML = svgs.beach || '';
document.getElementById('card-home').innerHTML = svgs.home || '';
document.getElementById('card-food').innerHTML = svgs.food || '';

document.getElementById('mcard-beach').innerHTML = svgs.beach || '';
document.getElementById('mcard-home').innerHTML = svgs.home || '';
document.getElementById('mcard-food').innerHTML = svgs.food || '';
</script>
</body>
</html>
"""

target_path = r"C:\Users\utkar\.gemini\antigravity\brain\5a7e273a-d136-4fdd-a792-d348a17bdaff\hisab-dashboard-design.html"
with open(target_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Generated dashboard design artifact at {target_path} ({len(html)} bytes)")
