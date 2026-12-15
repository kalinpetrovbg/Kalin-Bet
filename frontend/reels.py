from streamlit.components.v1 import html

ANIM_BASE_MS = 1800
STAGGER_MS = 200
REELS_COUNT = 4
ANIM_TOTAL_MS = ANIM_BASE_MS + (REELS_COUNT - 1) * STAGGER_MS  # 2400ms


def render_reels(
    targets: list[int],
    spin_key: str = "default",
    height: int = 180,
    duration_ms: int = 1800,
):
    """
    Animated 4-reel carousel (0–9) that spins and lands on `targets`.
    duration_ms is the base duration for reel 0; others are staggered +200ms each.
    """
    targets = (targets + [0, 0, 0, 0])[:4]
    cycles_rendered = 20  # plenty of buffer so we never scroll past

    html_code = f"""
    <style>
      .slot-wrap-{spin_key} {{
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        max-width: 480px;
        margin: 0 auto 0.75rem auto;
      }}
      .reel {{
        background: #111;
        border-radius: 10px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.25);
        overflow: hidden;
        height: {height}px;
        position: relative;
        border: 1px solid #2a2a2a;
      }}
      .digits {{ position: absolute; top: 0; left: 0; right: 0; will-change: transform; }}
      .digit {{
        height: {height//3}px;
        display: grid; place-items: center;
        font: 700 {height//3 - 12}px/1.1 ui-sans-serif, system-ui, Segoe UI, Roboto, Helvetica, Arial;
        color: #e6e6e6; letter-spacing: 1px;
      }}
      .reel::before, .reel::after {{
        content: ""; position: absolute; left: 0; right: 0; height: 28%;
        pointer-events: none; z-index: 2;
      }}
      .reel::before {{ top: 0; background: linear-gradient(180deg, rgba(17,17,17,0.95), rgba(17,17,17,0)); }}
      .reel::after  {{ bottom: 0; background: linear-gradient(0deg, rgba(17,17,17,0.95), rgba(17,17,17,0)); }}
      .midline {{ position: absolute; top: 50%; left: 0; right: 0; height: 0; border-top: 2px solid #4CAF50;
                 transform: translateY(-50%); z-index: 3; }}
    </style>

    <div class="slot-wrap-{spin_key}">
      {"".join(f'''
      <div class="reel" data-target="{d}">
        <div class="midline"></div>
        <div class="digits">
          {''.join(''.join(f'<div class="digit">{n}</div>' for n in range(10)) for _ in range(cycles_rendered))}
        </div>
      </div>
      ''' for d in targets)}
    </div>

    <script>
      (function() {{
        const reels = Array.from(document.querySelectorAll('.slot-wrap-{spin_key} .reel'));
        const digitHeight = {height//3};
        const digitsPerCycle = 10;
        const cyclesRendered = {cycles_rendered};
        const digitsAvailable = cyclesRendered * digitsPerCycle;
        const cyclesBase = 6;               // fixed
        const baseDuration = {duration_ms}; // ms
        const stagger = 200;                // ms per reel

        reels.forEach((reel, idx) => {{
          const target = parseInt(reel.getAttribute('data-target'), 10) || 0;
          const digitsEl = reel.querySelector('.digits');

          const finalIndexRaw = cyclesBase * digitsPerCycle + target;
          const safeCap = digitsAvailable - 3;
          const finalIndex = finalIndexRaw % safeCap;

          const offset = finalIndex * digitHeight - (digitHeight);
          const duration = baseDuration + idx * stagger;

          digitsEl.style.transition = "none";
          digitsEl.style.transform = "translateY(0px)";

          requestAnimationFrame(() => {{
            requestAnimationFrame(() => {{
              digitsEl.style.transition = `transform ${{duration}}ms cubic-bezier(0.19, 1, 0.22, 1)`;
              digitsEl.style.transform = `translateY(-${{offset}}px)`;
            }});
          }});
        }});
      }})();
    </script>
    """
    html(html_code, height=height + 12, scrolling=False)
