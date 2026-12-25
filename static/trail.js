(() => {
    const get = selector => document.querySelector(selector);
    const scene = get('.lost');
    const plate = get('.plate');
    const bubble = get('.speech');
    const pause = get('#pause');
    const next = get('#next');
    const party = get('#party');
    const walkers = document.querySelectorAll('.walker');
    const dog = get('#dog');
    const tail = get('#tail');
    const legs = document.querySelectorAll('.legs path');
    const look = get('#look');
    const eyes = get('#eyes');
    const torch = get('#torch');
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    const lines = [
        [0, 'Checked the cache?'],
        [1, 'Twice.'],
        [0, 'What about the other branch?'],
        [1, 'The dog brought it back.'],
        [2, 'Woof.'],
        [0, 'Any sign of the page?'],
        [1, 'Two signs. Neither says “page”.'],
        [0, 'Wait. I found a link!'],
        [1, 'Is it broken?'],
        [0, 'Very.'],
        [1, 'We’ve passed that tree before.'],
        [0, 'That’s a different tree.'],
        [1, 'It knows my name.'],
    ];
    let line = 0;
    let elapsed = 0;
    let spoke = 0;
    let last = 0;
    let frame;
    let paused = reduced.matches;

    function speak() {
        const [speaker, text] = lines[line];
        bubble.firstElementChild.textContent = text;
        bubble.style.setProperty('--tail', ['19%', '69%', '83%'][speaker]);
        bubble.style.left = ['57%', '62%', '68%'][speaker];
        spoke = elapsed;
    }
    function advance() {
        line = (line + 1) % lines.length;
        speak();
    }
    function walk(now) {
        elapsed += Math.min(64, now - (last || now));
        last = now;
        const t = elapsed / 1000;
        const x = 533 + 53 * Math.sin(t * .42);
        const direction = Math.cos(t * .42) < 0 ? -1 : 1;
        const step = Math.sin(t * 8);
        party.setAttribute('transform', `translate(${x} 333)`);
        walkers.forEach((walker, i) => {
            const lift = 2 * Math.abs(Math.sin(t * 8 + i));
            walker.setAttribute('transform', `translate(0 ${-lift}) scale(${direction} 1)`);
        });
        for (const [i, leg] of legs.entries()) {
            const side = i === 0 ? -1 : 1;
            const foot = side * (3 + 8 * step);
            const y = -4 - Math.max(0, side * Math.cos(t * 8)) * 4;
            leg.setAttribute('d', `M${side*3} -23L${foot*.6+2} -13 ${foot} ${y}h5`);
        }
        dog.setAttribute('transform', `translate(${7*Math.sin(t*2)} ${-4*Math.abs(Math.sin(t*6))}) scale(${direction} 1)`);
        tail.setAttribute('transform', `rotate(${22*Math.cos(15*t)} -15 -19)`);
        if (elapsed - spoke > 3650 && !bubble.matches(':hover, :focus-visible')) advance();
        frame = requestAnimationFrame(walk);
    }
    function sync() {
        cancelAnimationFrame(frame);
        last = 0;
        scene.classList.toggle('still', paused);
        pause.querySelector('span').textContent = paused ? 'Resume search' : 'Pause search';
        if (!paused && !document.hidden) frame = requestAnimationFrame(walk);
    }
    function aim(dx, dy) {
        look.setAttribute('transform', `rotate(${dx*10} 0 -54)`);
        eyes.setAttribute('transform', `translate(${dx*3} ${dy*1.3})`);
        torch.setAttribute('transform', `translate(32 -46) rotate(${dy*48})`);
    }
    scene.addEventListener('pointermove', event => {
        if (paused) return;
        const rect = plate.getBoundingClientRect();
        const x = (event.clientX - rect.left) * 900 / rect.width;
        const y = (event.clientY - rect.top) * 410 / rect.height;
        aim(Math.tanh((x-350)/90), Math.tanh((y-280)/125));
    });
    scene.addEventListener('pointerleave', () => aim(0, 0));
    pause.addEventListener('click', () => { paused = !paused; sync(); });
    reduced.addEventListener('change', () => { paused = reduced.matches; sync(); });
    document.addEventListener('visibilitychange', sync);
    next.addEventListener('click', advance);
    bubble.addEventListener('click', advance);
    bubble.hidden = pause.hidden = next.hidden = false;
    speak();
    sync();
})();
