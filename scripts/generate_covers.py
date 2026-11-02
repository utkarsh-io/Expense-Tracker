import os

covers = {
    "beach.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FDE8D3"/>
      <stop offset="60%" stop-color="#FCE1C5"/>
      <stop offset="100%" stop-color="#F5CBA7"/>
    </linearGradient>
    <linearGradient id="sea" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#5B8A8A"/>
      <stop offset="100%" stop-color="#3F6B6B"/>
    </linearGradient>
    <linearGradient id="pool" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#72B6B6"/>
      <stop offset="100%" stop-color="#4C9696"/>
    </linearGradient>
  </defs>
  <rect width="600" height="300" fill="url(#sky)"/>
  <!-- Sun -->
  <circle cx="340" cy="140" r="48" fill="#F39C6B" opacity="0.8"/>
  <!-- Distant mountains / coast -->
  <path d="M0 200 Q140 160 280 180 T600 170 L600 240 L0 240 Z" fill="#8EA99D" opacity="0.6"/>
  <path d="M0 190 Q200 170 400 195 T600 185 L600 240 L0 240 Z" fill="#6A8778" opacity="0.7"/>
  <!-- Sea -->
  <rect y="210" width="600" height="90" fill="url(#sea)"/>
  <!-- Pool terrace / deck -->
  <path d="M0 240 L600 220 L600 300 L0 300 Z" fill="#E8D5C0"/>
  <path d="M120 245 L480 232 L460 300 L80 300 Z" fill="url(#pool)"/>
  <!-- Tropical Palm silhouettes -->
  <path d="M-10 160 Q60 170 110 230 Q70 200 -10 180 Z" fill="#2E4A3D"/>
  <path d="M0 120 Q80 135 130 190 Q80 160 0 140 Z" fill="#233B30"/>
  <path d="M520 210 Q560 150 620 140 Q570 170 540 220 Z" fill="#233B30"/>
  <path d="M500 240 Q550 180 620 180 Q560 210 520 250 Z" fill="#2E4A3D"/>
</svg>""",

    "home.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <defs>
    <linearGradient id="wall" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#F4ECE1"/>
      <stop offset="100%" stop-color="#EADBCC"/>
    </linearGradient>
  </defs>
  <rect width="600" height="300" fill="url(#wall)"/>
  <!-- Sunlight cast through window -->
  <polygon points="120,0 260,0 340,300 140,300" fill="#FFF9ED" opacity="0.5"/>
  <!-- Window frame -->
  <rect x="80" y="30" width="140" height="150" rx="8" fill="#D8C7B5" opacity="0.5"/>
  <rect x="90" y="40" width="55" height="60" fill="#C5DFD8"/>
  <rect x="155" y="40" width="55" height="60" fill="#C5DFD8"/>
  <rect x="90" y="110" width="55" height="60" fill="#C5DFD8"/>
  <rect x="155" y="110" width="55" height="60" fill="#C5DFD8"/>
  <!-- Modern Sofa -->
  <rect x="250" y="150" width="260" height="70" rx="18" fill="#C06C52"/>
  <rect x="270" y="130" width="220" height="50" rx="14" fill="#AA5B43"/>
  <rect x="250" y="170" width="35" height="50" rx="10" fill="#AA5B43"/>
  <rect x="475" y="170" width="35" height="50" rx="10" fill="#AA5B43"/>
  <!-- Sofa legs -->
  <line x1="280" y1="220" x2="275" y2="245" stroke="#4A3428" stroke-width="5" stroke-linecap="round"/>
  <line x1="480" y1="220" x2="485" y2="245" stroke="#4A3428" stroke-width="5" stroke-linecap="round"/>
  <!-- Wooden floor -->
  <rect y="245" width="600" height="55" fill="#D3A982"/>
  <line x1="0" y1="265" x2="600" y2="265" stroke="#BA8C65" stroke-width="1.5"/>
  <line x1="0" y1="285" x2="600" y2="285" stroke="#BA8C65" stroke-width="1.5"/>
  <!-- Potted Monstera / Fiddle Leaf Plant -->
  <path d="M490 220 L515 220 L510 260 L495 260 Z" fill="#FAF6EE"/>
  <circle cx="500" cy="180" r="24" fill="#3D634C"/>
  <circle cx="525" cy="195" r="20" fill="#2E4E3B"/>
  <circle cx="510" cy="160" r="18" fill="#4D775E"/>
</svg>""",

    "food.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <rect width="600" height="300" fill="#F3ECE2"/>
  <!-- Table surface -->
  <rect y="70" width="600" height="230" fill="#E8D7C3"/>
  <!-- Table runner -->
  <rect x="100" y="70" width="400" height="230" fill="#FDFBF7"/>
  <!-- Plate 1 (Main brunch) -->
  <circle cx="210" cy="180" r="65" fill="#FFFFFF" stroke="#DDD1C1" stroke-width="2"/>
  <circle cx="210" cy="180" r="50" fill="#FBF7EE"/>
  <circle cx="195" cy="170" r="22" fill="#E8A948"/> <!-- Avocado / egg toast -->
  <circle cx="195" cy="170" r="10" fill="#F57C00"/>
  <circle cx="228" cy="190" r="14" fill="#C04A3A"/> <!-- berries / tomato -->
  <!-- Plate 2 (Pastry / Bakery) -->
  <circle cx="390" cy="160" r="50" fill="#FFFFFF" stroke="#DDD1C1" stroke-width="2"/>
  <path d="M370 160 Q390 140 410 160 Q390 175 370 160 Z" fill="#D38A4B"/> <!-- Croissant -->
  <!-- Coffee Cups -->
  <circle cx="110" cy="130" r="25" fill="#FFFFFF" stroke="#DDD1C1" stroke-width="2"/>
  <circle cx="110" cy="130" r="18" fill="#6B4226"/>
  <circle cx="110" cy="130" r="8" fill="#C89D7C" opacity="0.6"/>
  <circle cx="480" cy="200" r="28" fill="#FFFFFF" stroke="#DDD1C1" stroke-width="2"/>
  <circle cx="480" cy="200" r="20" fill="#A87A51"/>
  <!-- Cutlery -->
  <rect x="135" y="150" width="5" height="55" rx="2" fill="#B0A495"/>
  <rect x="285" y="150" width="5" height="55" rx="2" fill="#B0A495"/>
  <!-- Olive branch garnish -->
  <path d="M300 230 Q330 220 360 235" stroke="#5A7859" stroke-width="3" fill="none"/>
  <circle cx="320" cy="223" r="5" fill="#5A7859"/>
  <circle cx="342" cy="225" r="5" fill="#5A7859"/>
</svg>""",

    "road_trip.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <defs>
    <linearGradient id="skyRoad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FCD5A4"/>
      <stop offset="70%" stop-color="#FCE6C8"/>
      <stop offset="100%" stop-color="#F2D7B3"/>
    </linearGradient>
  </defs>
  <rect width="600" height="300" fill="url(#skyRoad)"/>
  <!-- Golden hour sun -->
  <circle cx="300" cy="150" r="60" fill="#E96F4B"/>
  <!-- Canyons / Mountains -->
  <polygon points="0,210 110,130 220,210" fill="#C86A4B"/>
  <polygon points="160,210 270,110 390,210" fill="#AF5337"/>
  <polygon points="330,210 440,120 560,210" fill="#C86A4B"/>
  <polygon points="460,210 540,140 600,210" fill="#99462E"/>
  <!-- Desert ground -->
  <rect y="200" width="600" height="100" fill="#E5AA70"/>
  <!-- Highway extending to horizon -->
  <polygon points="285,190 315,190 480,300 120,300" fill="#4A4E58"/>
  <!-- Road yellow dashed line -->
  <polygon points="298,190 302,190 305,300 295,300" fill="#F7CA45" stroke="#F7CA45" stroke-dasharray="14 12"/>
  <!-- Road side barrier posts -->
  <circle cx="300" cy="180" r="10" fill="none"/>
</svg>""",

    "camping.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <defs>
    <linearGradient id="campSky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1E2A38"/>
      <stop offset="60%" stop-color="#34485D"/>
      <stop offset="100%" stop-color="#E28965"/>
    </linearGradient>
  </defs>
  <rect width="600" height="300" fill="url(#campSky)"/>
  <!-- Crescent Moon / Stars -->
  <circle cx="100" cy="60" r="18" fill="#FFF3D6"/>
  <circle cx="107" cy="55" r="16" fill="#1E2A38"/>
  <!-- Mountain silhouettes -->
  <polygon points="-20,220 140,90 320,220" fill="#253545"/>
  <polygon points="180,220 340,70 500,220" fill="#1C2733"/>
  <polygon points="380,220 490,110 620,220" fill="#253545"/>
  <!-- Pine trees forest line -->
  <polygon points="20,220 40,160 60,220" fill="#152129"/>
  <polygon points="50,220 75,150 100,220" fill="#101920"/>
  <polygon points="500,220 525,150 550,220" fill="#101920"/>
  <polygon points="535,220 560,160 585,220" fill="#152129"/>
  <!-- Lake / campsite bank -->
  <rect y="220" width="600" height="80" fill="#18231C"/>
  <!-- A-Frame Tent -->
  <polygon points="280,180 340,180 380,260 240,260" fill="#D36B46"/>
  <polygon points="310,180 340,180 380,260 310,260" fill="#BA5533"/>
  <polygon points="290,260 310,210 330,260" fill="#FFF2D6"/> <!-- Tent opening -->
  <!-- Campfire glow -->
  <circle cx="410" cy="255" r="16" fill="#F7A13B" opacity="0.4"/>
  <polygon points="405,260 410,242 415,260" fill="#E85D22"/>
  <polygon points="408,260 412,248 416,260" fill="#F7CA45"/>
</svg>""",

    "city.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <defs>
    <linearGradient id="cityDusk" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#4E3B59"/>
      <stop offset="60%" stop-color="#B26569"/>
      <stop offset="100%" stop-color="#EAA178"/>
    </linearGradient>
  </defs>
  <rect width="600" height="300" fill="url(#cityDusk)"/>
  <!-- Back skyline -->
  <rect x="60" y="110" width="60" height="190" fill="#654562" opacity="0.6"/>
  <rect x="150" y="80" width="70" height="220" fill="#583C56" opacity="0.6"/>
  <rect x="330" y="100" width="80" height="200" fill="#654562" opacity="0.6"/>
  <rect x="460" y="70" width="65" height="230" fill="#583C56" opacity="0.6"/>
  <!-- Foreground architecture -->
  <rect x="20" y="140" width="80" height="160" rx="4" fill="#2E2437"/>
  <rect x="110" y="100" width="90" height="200" rx="4" fill="#221A2A"/>
  <!-- Tower spire -->
  <polygon points="245,60 250,20 255,60" fill="#EAA178"/>
  <rect x="220" y="60" width="60" height="240" rx="4" fill="#1C1523"/>
  <rect x="300" y="130" width="85" height="170" rx="4" fill="#2A1F33"/>
  <rect x="400" y="110" width="75" height="190" rx="4" fill="#221A2A"/>
  <rect x="490" y="150" width="90" height="150" rx="4" fill="#2E2437"/>
  <!-- Glowing warm windows -->
  <circle cx="140" cy="130" r="3" fill="#FAD187"/>
  <circle cx="160" cy="130" r="3" fill="#FAD187"/>
  <circle cx="140" cy="155" r="3" fill="#FAD187"/>
  <circle cx="160" cy="175" r="3" fill="#FAD187"/>
  <circle cx="240" cy="100" r="3" fill="#FAD187"/>
  <circle cx="260" cy="100" r="3" fill="#FAD187"/>
  <circle cx="240" cy="130" r="3" fill="#FAD187"/>
  <circle cx="330" cy="160" r="3" fill="#FAD187"/>
  <circle cx="350" cy="180" r="3" fill="#FAD187"/>
  <circle cx="430" cy="140" r="3" fill="#FAD187"/>
  <circle cx="450" cy="160" r="3" fill="#FAD187"/>
</svg>""",

    "party.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <rect width="600" height="300" fill="#271E2F"/>
  <!-- Ambient celebration lights -->
  <circle cx="150" cy="80" r="60" fill="#934676" opacity="0.4"/>
  <circle cx="450" cy="100" r="70" fill="#E87A5D" opacity="0.3"/>
  <circle cx="300" cy="160" r="80" fill="#5F3B77" opacity="0.4"/>
  <!-- Confetti ribbons & geometric sparkles -->
  <rect x="80" y="40" width="14" height="6" rx="3" fill="#F5C058" transform="rotate(25 80 40)"/>
  <rect x="220" y="60" width="16" height="6" rx="3" fill="#E05B6F" transform="rotate(-35 220 60)"/>
  <rect x="380" y="45" width="14" height="6" rx="3" fill="#69C4B8" transform="rotate(45 380 45)"/>
  <rect x="490" y="75" width="16" height="6" rx="3" fill="#F5C058" transform="rotate(-20 490 75)"/>
  <circle cx="140" cy="140" r="4" fill="#F5C058"/>
  <circle cx="470" cy="160" r="5" fill="#E05B6F"/>
  <circle cx="270" cy="70" r="4" fill="#69C4B8"/>
  <!-- Clinking Champagne Flutes -->
  <!-- Left glass (tilted right) -->
  <g transform="translate(260, 180) rotate(15)">
    <path d="M-14 -70 L14 -70 L10 -15 Q0 0 -10 -15 Z" fill="#FDE7A9" opacity="0.85"/>
    <line x1="0" y1="0" x2="0" y2="40" stroke="#E3C988" stroke-width="3"/>
    <ellipse cx="0" cy="40" rx="16" ry="4" fill="#E3C988"/>
  </g>
  <!-- Right glass (tilted left) -->
  <g transform="translate(340, 180) rotate(-15)">
    <path d="M-14 -70 L14 -70 L10 -15 Q0 0 -10 -15 Z" fill="#FDE7A9" opacity="0.85"/>
    <line x1="0" y1="0" x2="0" y2="40" stroke="#E3C988" stroke-width="3"/>
    <ellipse cx="0" cy="40" rx="16" ry="4" fill="#E3C988"/>
  </g>
  <!-- Clink sparkle -->
  <polygon points="300,105 304,115 315,118 304,122 300,132 296,122 285,118 296,115" fill="#FFFFFF"/>
</svg>""",

    "travel.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <defs>
    <linearGradient id="travelSky" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#49729B"/>
      <stop offset="50%" stop-color="#80A7CA"/>
      <stop offset="100%" stop-color="#F2C5A0"/>
    </linearGradient>
  </defs>
  <rect width="600" height="300" fill="url(#travelSky)"/>
  <!-- Sunset orb -->
  <circle cx="480" cy="200" r="45" fill="#FCE1BE" opacity="0.9"/>
  <!-- Soft fluffy Cloud banks -->
  <ellipse cx="140" cy="240" rx="100" ry="40" fill="#FFFFFF" opacity="0.85"/>
  <ellipse cx="230" cy="220" rx="80" ry="45" fill="#FFFFFF" opacity="0.9"/>
  <ellipse cx="360" cy="250" rx="120" ry="50" fill="#FFFFFF" opacity="0.85"/>
  <ellipse cx="480" cy="235" rx="90" ry="40" fill="#FFFFFF" opacity="0.95"/>
  <!-- Airplane ascending -->
  <g transform="translate(240, 100) rotate(-22)">
    <!-- Fuselage -->
    <path d="M-50,0 Q30,-6 70,0 Q30,6 -50,0 Z" fill="#FFFFFF"/>
    <!-- Main wings -->
    <polygon points="0,-4 15,-45 32,-45 15,-4" fill="#E8EEF5"/>
    <polygon points="0,4 15,45 32,45 15,4" fill="#D3DEEB"/>
    <!-- Tail fin -->
    <polygon points="-46,-2 -35,-24 -24,-24 -36,-2" fill="#C0402A"/>
    <!-- Cockpit window -->
    <ellipse cx="56" cy="-2" rx="4" ry="2" fill="#3D5A73"/>
  </g>
  <!-- Vapor contrail line -->
  <line x1="40" y1="210" x2="200" y2="135" stroke="#FFFFFF" stroke-width="3" stroke-dasharray="10 8" opacity="0.5"/>
</svg>""",

    "wedding.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <rect width="600" height="300" fill="#FAF5F0"/>
  <!-- Delicate botanical archway -->
  <path d="M180 300 Q180 80 300 80 Q420 80 420 300" stroke="#C4B097" stroke-width="4" fill="none"/>
  <!-- Floral clusters -->
  <!-- Left arch flowers -->
  <circle cx="190" cy="180" r="14" fill="#E8B4B8"/>
  <circle cx="178" cy="195" r="12" fill="#F4DCD6"/>
  <circle cx="205" cy="192" r="10" fill="#D29197"/>
  <circle cx="180" cy="165" r="8" fill="#7A9A85"/>
  <!-- Top arch flowers -->
  <circle cx="300" cy="80" r="18" fill="#E8B4B8"/>
  <circle cx="280" cy="86" r="14" fill="#F4DCD6"/>
  <circle cx="320" cy="88" r="14" fill="#E59FA5"/>
  <circle cx="300" cy="62" r="9" fill="#7A9A85"/>
  <!-- Right arch flowers -->
  <circle cx="410" cy="190" r="14" fill="#E8B4B8"/>
  <circle cx="422" cy="205" r="12" fill="#F4DCD6"/>
  <circle cx="396" cy="202" r="10" fill="#D29197"/>
  <circle cx="420" cy="175" r="8" fill="#7A9A85"/>
  <!-- Intertwined gold rings in center -->
  <circle cx="292" cy="185" r="22" stroke="#D4AF37" stroke-width="4" fill="none"/>
  <circle cx="312" cy="185" r="22" stroke="#E6C86E" stroke-width="4" fill="none"/>
</svg>""",

    "work.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <rect width="600" height="300" fill="#ECEFF2"/>
  <!-- Studio window / architectural grid -->
  <rect x="360" y="20" width="200" height="150" fill="#DFE5EB" rx="4"/>
  <line x1="460" y1="20" x2="460" y2="170" stroke="#CCD5DE" stroke-width="2"/>
  <line x1="360" y1="95" x2="560" y2="95" stroke="#CCD5DE" stroke-width="2"/>
  <!-- Minimalist wooden desk -->
  <rect y="170" width="600" height="130" fill="#D2BBA0"/>
  <rect y="170" width="600" height="10" fill="#C0A78B"/>
  <!-- Laptop -->
  <polygon points="230,225 350,225 365,245 215,245" fill="#A4B0BD"/>
  <rect x="235" y="150" width="110" height="75" rx="6" fill="#242B33"/>
  <rect x="240" y="155" width="100" height="65" rx="3" fill="#4F708F"/>
  <!-- Ceramic mug with pencil -->
  <rect x="150" y="185" width="26" height="32" rx="4" fill="#FFFFFF"/>
  <line x1="160" y1="170" x2="160" y2="195" stroke="#E57373" stroke-width="4" stroke-linecap="round"/>
  <!-- Minimalist Task lamp -->
  <path d="M440 230 L455 120 L425 110" stroke="#333E48" stroke-width="4" fill="none"/>
  <path d="M410 115 L435 105 L445 125 Z" fill="#E07A5F"/>
  <ellipse cx="440" cy="230" rx="18" ry="5" fill="#333E48"/>
</svg>""",

    "sports.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <rect width="600" height="300" fill="#1C402E"/>
  <!-- Pitch green field lines -->
  <rect x="40" y="30" width="520" height="240" rx="6" stroke="#FFFFFF" stroke-width="3" fill="#25553D" opacity="0.95"/>
  <line x1="300" y1="30" x2="300" y2="270" stroke="#FFFFFF" stroke-width="3"/>
  <circle cx="300" cy="150" r="50" stroke="#FFFFFF" stroke-width="3" fill="none"/>
  <circle cx="300" cy="150" r="4" fill="#FFFFFF"/>
  <!-- Penalty boxes -->
  <rect x="40" y="90" width="70" height="120" stroke="#FFFFFF" stroke-width="3" fill="none"/>
  <rect x="490" y="90" width="70" height="120" stroke="#FFFFFF" stroke-width="3" fill="none"/>
  <!-- Soccer Ball -->
  <circle cx="240" cy="130" r="24" fill="#FFFFFF" stroke="#333333" stroke-width="2"/>
  <polygon points="240,118 250,126 246,138 234,138 230,126" fill="#222222"/>
</svg>""",

    "shopping.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <rect width="600" height="300" fill="#F8F1EB"/>
  <!-- Podium surface -->
  <ellipse cx="300" cy="245" rx="220" ry="40" fill="#E9DBD0"/>
  <!-- Shopping bag 1 (Terracotta) -->
  <rect x="180" y="110" width="110" height="135" rx="8" fill="#C0402A"/>
  <path d="M210 110 Q210 75 235 75 Q260 75 260 110" stroke="#FFFFFF" stroke-width="4" fill="none"/>
  <!-- Shopping bag 2 (Kraft / Beige) -->
  <rect x="270" y="130" width="130" height="120" rx="8" fill="#D3A982"/>
  <path d="M305 130 Q305 98 335 98 Q365 98 365 130" stroke="#4A3428" stroke-width="4" fill="none"/>
  <rect x="295" y="165" width="80" height="6" rx="3" fill="#AA7E56"/>
  <!-- Shopping bag 3 (Small Forest Green) -->
  <rect x="380" y="165" width="85" height="90" rx="6" fill="#2E5A44"/>
  <path d="M405 165 Q405 140 422 140 Q440 140 440 165" stroke="#FFFFFF" stroke-width="3" fill="none"/>
</svg>""",

    "default.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 300" width="100%" height="100%">
  <defs>
    <linearGradient id="warmDune" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FBF6EE"/>
      <stop offset="60%" stop-color="#F3E5D3"/>
      <stop offset="100%" stop-color="#E7CDB0"/>
    </linearGradient>
  </defs>
  <rect width="600" height="300" fill="url(#warmDune)"/>
  <!-- Rising sun orb -->
  <circle cx="300" cy="150" r="55" fill="#C0402A" opacity="0.85"/>
  <!-- Soft rolling sand hills -->
  <path d="M0 220 Q150 170 300 210 T600 180 L600 300 L0 300 Z" fill="#D9AC82" opacity="0.7"/>
  <path d="M0 240 Q180 200 360 235 T600 215 L600 300 L0 300 Z" fill="#BF8A5C" opacity="0.85"/>
  <path d="M0 265 Q220 230 420 260 T600 245 L600 300 L0 300 Z" fill="#996338"/>
</svg>"""
}

target_dir = r"c:\Users\utkar\Desktop\Expense-Tracker\frontend\public\covers"
for filename, svg_content in covers.items():
    filepath = os.path.join(target_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(svg_content)
print(f"Generated {len(covers)} SVG covers successfully.")
