/* 3D network background and tilt effects. Plain canvas, no libraries. */
(() => {
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const mouse = { x: 0, y: 0 };
    window.addEventListener("pointermove", (e) => {
        mouse.x = e.clientX / window.innerWidth - 0.5;
        mouse.y = e.clientY / window.innerHeight - 0.5;
    });

    document.querySelectorAll("canvas.net").forEach((canvas) => {
        const ctx = canvas.getContext("2d");
        const random = () => Math.random() * 2 - 1;
        let width, height, points, visible = true, turnY = 0, tiltX = 0;

        function resize() {
            const ratio = Math.min(window.devicePixelRatio || 1, 2);
            width = canvas.clientWidth;
            height = canvas.clientHeight;
            canvas.width = width * ratio;
            canvas.height = height * ratio;
            ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
            // Fewer points on small screens keeps phones smooth
            const count = Math.max(45, Math.min(130, Math.round(width / 10)));
            points = Array.from({ length: count }, () => ({ x: random(), y: random(), z: random() }));
            draw(0);
        }

        function draw(time) {
            ctx.clearRect(0, 0, width, height);
            turnY += (mouse.x * 0.9 - turnY) * 0.04;
            tiltX += (mouse.y * 0.5 - tiltX) * 0.04;
            const a = time * 0.00008 + turnY;
            const cosA = Math.cos(a), sinA = Math.sin(a);
            const cosB = Math.cos(tiltX), sinB = Math.sin(tiltX);

            // Rotate each point in 3D, then project: nearer points look bigger and brighter
            const shown = points.map((p) => {
                const x = p.x * cosA - p.z * sinA;
                const z1 = p.x * sinA + p.z * cosA;
                const y = p.y * cosB - z1 * sinB;
                const z = p.y * sinB + z1 * cosB;
                const scale = 2.6 / (2.6 + z);
                return {
                    x, y, z, scale,
                    sx: width / 2 + x * scale * width * 0.52,
                    sy: height / 2 + y * scale * height * 0.55,
                };
            });

            ctx.lineWidth = 1;
            for (let i = 0; i < shown.length; i++) {
                for (let j = i + 1; j < shown.length; j++) {
                    const p = shown[i], q = shown[j];
                    const gap = Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z);
                    if (gap > 0.66) continue;
                    ctx.strokeStyle = `rgba(255, 128, 112, ${(1 - gap / 0.66) * 0.45 * p.scale * q.scale})`;
                    ctx.beginPath();
                    ctx.moveTo(p.sx, p.sy);
                    ctx.lineTo(q.sx, q.sy);
                    ctx.stroke();
                }
            }
            shown.forEach((p) => {
                const size = 4.5 * p.scale ** 2;
                ctx.fillStyle = `rgba(255, 106, 96, ${Math.min(1, 0.55 * p.scale ** 2)})`;
                ctx.fillRect(p.sx - size / 2, p.sy - size / 2, size, size);
            });
        }

        function loop(time) {
            if (visible) draw(time);
            requestAnimationFrame(loop);
        }

        resize();
        new ResizeObserver(resize).observe(canvas);
        // Stop drawing when scrolled out of view
        new IntersectionObserver((entries) => visible = entries[0].isIntersecting).observe(canvas);
        if (!still) requestAnimationFrame(loop);
    });

    /* Cards lean towards the mouse (not on touch screens) */
    if (still || !window.matchMedia("(hover: hover)").matches) return;
    const lean = (target, area, strength) => {
        area.addEventListener("pointermove", (e) => {
            const box = area.getBoundingClientRect();
            const x = (e.clientX - box.left) / box.width - 0.5;
            const y = (e.clientY - box.top) / box.height - 0.5;
            target.style.transform =
                `perspective(800px) rotateX(${-y * strength}deg) rotateY(${x * strength}deg)`;
        });
        area.addEventListener("pointerleave", () => target.style.transform = "");
    };
    const sheet = document.querySelector(".sheet");
    if (sheet) lean(sheet, document.querySelector(".hero"), 24);
    document.querySelectorAll(".features div, .steps li, .results .box:not(details)")
        .forEach((card) => lean(card, card, card.offsetWidth > 700 ? 3 : 9));
})();
