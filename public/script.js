// Darkweb warning message
document.addEventListener('DOMContentLoaded', function() {
    const warning = document.createElement('div');
    warning.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: rgba(0,0,0,0.9);
        color: #ff4444;
        padding: 1rem;
        border: 1px solid #ff4444;
        font-family: 'Courier Prime', monospace;
        font-size: 0.8rem;
        z-index: 1002;
        max-width: 300px;
        backdrop-filter: blur(10px);
    `;
    warning.innerHTML = `
        <div>WARNING: TOR ACCESS REQUIRED</div>
        <div style="color: #00ff00; margin-top: 0.5rem; font-size: 0.7rem;">
            This site contains tools for advanced users only<br>
            [STATUS: ONLINE] <span class="cursor">█</span>
        </div>
    `;
    document.body.appendChild(warning);
    
    // Auto-remove after 5 seconds
    setTimeout(() => warning.remove(), 5000);
});
// Matrix Rain Background (Hacker Effect)
function initMatrixRain() {
    const canvas = document.createElement('canvas');
    canvas.id = 'matrix-bg';
    canvas.style.cssText = 'position:fixed;top:0;left:0;width:100%;height:100%;z-index:0;pointer-events:none;';
    document.body.appendChild(canvas);
    
    const ctx = canvas.getContext('2d');
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    
    const chars = '01アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲンガギグゲゴザジズゼゾダヂヅデドバビブベボパピプペポ';
    const fontSize = 14;
    const columns = canvas.width / fontSize;
    const drops = Array(Math.floor(columns)).fill(1);
    
    function draw() {
        ctx.fillStyle = 'rgba(0,0,0,0.05)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = '#00ff41';
        ctx.font = `${fontSize}px monospace`;
        
        drops.forEach((y, i) => {
            const text = chars[Math.floor(Math.random() * chars.length)];
            ctx.fillText(text, i * fontSize, y * fontSize);
            
            if (y * fontSize > canvas.height && Math.random() > 0.975) {
                drops[i] = 0;
            }
            drops[i]++;
        });
    }
    
    setInterval(draw, 50);
    window.addEventListener('resize', () => {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    });
}

// Initialize Matrix rain
initMatrixRain();
