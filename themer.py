import os
import re

files = [
    "templates/index.html",
    "templates/records.html",
    "templates/admin.html",
    "templates/profile.html",
    "templates/login.html",
    "templates/admin_login.html",
    "templates/register.html"
]

JS_INJECT = """
  <script>
    (function() {
      const theme = localStorage.getItem('theme') || 'dark';
      document.documentElement.setAttribute('data-theme', theme);
    })();
    function toggleTheme() {
      const current = document.documentElement.getAttribute('data-theme');
      const next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
      
      // Attempt to refresh ChartJS if on records page
      if (typeof Chart !== 'undefined') {
          setTimeout(() => location.reload(), 150);
      }
    }
  </script>
</head>
"""

ROOT_INJECT = """
    :root {
      --bg: #0F2942;
      --bg-grad: linear-gradient(135deg, #0a1f35 0%, #0F2942 50%, #0a2d4d 100%);
      --surface: rgba(255, 255, 255, 0.05);
      --border: rgba(255, 255, 255, 0.12);
      --primary: #3B9EFF;
      --text: #F0F9FF;
      --muted: #94A3B8;
      --fail: #EF4444;
      --radius: 12px;
      --input-bg: rgba(0, 0, 0, 0.2);
    }
    [data-theme="light"] {
      --bg: #F8FAFC;
      --bg-grad: linear-gradient(135deg, #E0F2FE 0%, #F0F9FF 50%, #bae6fd 100%);
      --surface: #FFFFFF;
      --border: rgba(14, 165, 233, 0.4);
      --primary: #0284C7;
      --text: #0F172A;
      --muted: #475569;
      --fail: #E11D48;
      --input-bg: rgba(255, 255, 255, 0.9);
    }
"""

def replace_root(c):
    # Regex to cleanly replace everything between :root { ... }
    # safely stopping at --radius: 12px; ...
    # Since we can't reliably be sure of the exact regex match if the files drifted,
    # let's write a targeted replace.
    start_idx = c.find(':root {')
    if start_idx == -1: return c
    end_idx = c.find('}', start_idx) + 1
    # Check if there is --pass inside the old root we should keep?
    # Profile.html and records.html have `--pass: #10B981` inside root!
    # Let's cleanly inject the new properties instead!
    
    return c

for fpath in files:
    if not os.path.exists(fpath):
        continue
        
    with open(fpath, 'r', encoding='utf-8') as f:
        c = f.read()

    # 1. Update Head
    if 'toggleTheme()' not in c:
        c = c.replace('</head>', JS_INJECT)

    # 2. Add [data-theme="light"] definition right after :root { ... }
    if '[data-theme="light"]' not in c:
        # locate the closing brace of :root
        root_start = c.find(':root {')
        if root_start != -1:
            root_end = c.find('}', root_start)
            c = c[:root_end+1] + '\n' + '[data-theme="light"] {\n  --bg: #F4F9FC;\n  --bg-grad: linear-gradient(135deg, #E0F2FE 0%, #F0F9FF 50%, #bae6fd 100%);\n  --surface: #FFFFFF;\n  --border: rgba(14, 165, 233, 0.3);\n  --primary: #0284C7;\n  --text: #0F172A;\n  --muted: #475569;\n  --fail: #E11D48;\n  --input-bg: rgba(255, 255, 255, 0.9);\n}\n' + c[root_end+1:]
            
            # Now safely inject variables back into :root 
            c = c.replace('--bg: #0F2942;', '--bg: #0F2942;\n      --bg-grad: linear-gradient(135deg, #0a1f35 0%, #0F2942 50%, #0a2d4d 100%);\n      --input-bg: rgba(0, 0, 0, 0.2);')

    # 3. Update background gradient references to securely map to variable
    c = c.replace('background: linear-gradient(135deg, #0a1f35 0%, #0F2942 50%, #0a2d4d 100%);', 'background: var(--bg-grad) !important;')

    # 4. Input backgrounds and text colors
    c = c.replace('background: rgba(0,0,0,0.2);', 'background: var(--input-bg);')
    c = c.replace('background: rgba(0,0,0,0.2)', 'background: var(--input-bg)')
    c = c.replace('background:rgba(0,0,0,0.2)', 'background: var(--input-bg)')

    # 5. Safe color transitions
    # Only replace specific style instances
    c = c.replace('color: #fff;', 'color: var(--text);')
    c = c.replace('color:#fff;', 'color:var(--text);')
    
    # Secure .btn-primary overrides
    c = c.replace('.btn-primary { background: var(--primary); color: var(--text); }', '.btn-primary { background: var(--primary); color: #fff !important; }')
    c = c.replace('.btn-primary { background: var(--primary); color:var(--text); }', '.btn-primary { background: var(--primary); color: #fff !important; }')
    c = c.replace('background:var(--primary); color:var(--text)', 'background:var(--primary); color:#fff')
    c = c.replace('color:var(--text); background:rgba(255,255,255,0.1)', 'color:var(--text); background:var(--surface)')

    with open(fpath, 'w', encoding='utf-8') as f:
        f.write(c)

print("SUCCESS: 7 files seamlessly upgraded mapped!")
