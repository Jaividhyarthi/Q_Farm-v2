/* Q-Farm JS */

function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebar-overlay');
    sidebar.classList.toggle('open');
    if (overlay) overlay.classList.toggle('show');
}

// Close sidebar on overlay click
document.addEventListener('DOMContentLoaded', () => {
    const overlay = document.getElementById('sidebar-overlay');
    if (overlay) {
        overlay.addEventListener('click', toggleSidebar);
    }

    // Auto-dismiss flash messages
    document.querySelectorAll('.flash-msg').forEach(msg => {
        setTimeout(() => {
            msg.style.opacity = '0';
            msg.style.transform = 'translateY(-10px)';
            setTimeout(() => msg.remove(), 300);
        }, 5000);
    });

    // Range slider value display
    document.querySelectorAll('.form-range').forEach(range => {
        const valueDisplay = document.getElementById(range.id + '_val');
        if (valueDisplay) {
            range.addEventListener('input', () => {
                valueDisplay.textContent = range.value;
            });
        }
    });

    // Animate gauge on load
    document.querySelectorAll('.gauge-fill').forEach(gauge => {
        const target = gauge.dataset.value;
        if (target) {
            const circumference = 2 * Math.PI * 60;
            const offset = circumference * (1 - target / 100);
            gauge.style.strokeDasharray = `${circumference - offset} ${offset}`;
        }
    });

    // Animate confidence bars
    document.querySelectorAll('.confidence-fill').forEach(bar => {
        const width = bar.dataset.width;
        if (width) {
            setTimeout(() => { bar.style.width = width + '%'; }, 200);
        }
    });

    // Animate feature importance bars
    document.querySelectorAll('.fi-bar-fill').forEach(bar => {
        const width = bar.dataset.width;
        if (width) {
            setTimeout(() => { bar.style.width = width + '%'; }, 300);
        }
    });
});

// Advisory page: fetch advisories via API
async function generateAdvisory() {
    const btn = document.getElementById('advisory-btn');
    const container = document.getElementById('advisory-results');
    if (!btn || !container) return;

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Analyzing...';

    const data = {};
    document.querySelectorAll('#advisory-form input, #advisory-form select').forEach(el => {
        data[el.name] = el.value;
    });

    try {
        const resp = await fetch('/api/advisory', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        const result = await resp.json();

        if (result.success) {
            container.innerHTML = result.advisories.map(a => `
                <div class="advisory-card ${a.type}">
                    <div>
                        <div class="advisory-title">${a.title}</div>
                        <div class="advisory-text">${a.text}</div>
                    </div>
                </div>
            `).join('');
        } else {
            container.innerHTML = '<p class="text-danger">Error generating advisory.</p>';
        }
    } catch (e) {
        container.innerHTML = '<p class="text-danger">Network error. Please try again.</p>';
    }

    btn.disabled = false;
    btn.innerHTML = 'Generate Advisory';
}
