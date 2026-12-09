// Drawer menu, copied from the Philadelphia Argentine Tango School site
// (pats/website/js/menu.js) so both sites behave the same way.
// The drawer slides in from the left, below the header. With a mouse it
// opens on hover and submenus show as flyouts beside it; on touch screens
// tapping MENU opens it and tapping a group expands its submenu.
// Unlike the PATS site, the menu items are plain HTML in each page, so this
// script only wires up the behavior.

(function() {
  'use strict';

  let isMenuOpen = false;
  let hoverCloseTimeout = null;
  let hoverOpenedAt = 0;

  // How long the pointer may be outside the drawer before it closes
  const DRAWER_CLOSE_DELAY = 400;

  // Flyout "aim" state - see handleDrawerMouseover()
  const AIM_DELAY = 300;
  const AIM_TOLERANCE = 75;
  const mouseLocs = [];
  let activeGroup = null;
  let aimTimeout = null;
  let lastDelayLoc = null;

  // Only devices with a real mouse get hover-to-open; touch has no hover
  const hoverQuery = window.matchMedia('(hover: hover) and (pointer: fine)');

  let menuToggle, menuDrawer;

  function init() {
    menuToggle = document.getElementById('menu-toggle');
    menuDrawer = document.getElementById('menu-drawer');
    if (!menuToggle || !menuDrawer) return;

    menuToggle.addEventListener('click', toggleMenu);
    attachHoverOpen(menuToggle);
    attachHoverOpen(menuDrawer);
    menuDrawer.addEventListener('mouseover', handleDrawerMouseover);
    document.addEventListener('mousemove', trackMouse);

    // Close menu when clicking outside
    document.addEventListener('click', function(e) {
      if (isMenuOpen &&
          !menuDrawer.contains(e.target) &&
          !menuToggle.contains(e.target)) {
        closeMenu();
      }
    });

    // Group headers: on touch, toggle the submenu; with a mouse, show its
    // flyout right away
    menuDrawer.querySelectorAll('.drawer-menu-parent').forEach(function(el) {
      el.addEventListener('click', function(e) {
        if (e.target.closest('.drawer-menu-toggle')) return;
        const group = this.closest('.drawer-menu-group');
        if (!hoverQuery.matches) {
          toggleGroup(group);
        } else {
          clearTimeout(aimTimeout);
          setActiveGroup(group);
        }
      });
    });

    // Chevron button always just toggles
    menuDrawer.querySelectorAll('.drawer-menu-toggle').forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        toggleGroup(this.closest('.drawer-menu-group'));
      });
    });
  }

  function toggleMenu(e) {
    e.stopPropagation();
    // With a mouse, hovering MENU already opened the drawer, so a click that
    // follows right after is meant to open it too - don't let it close it.
    if (isMenuOpen && hoverQuery.matches && Date.now() - hoverOpenedAt < 1000) {
      return;
    }
    if (isMenuOpen) {
      closeMenu();
    } else {
      openMenu();
    }
  }

  function openMenu() {
    isMenuOpen = true;
    menuDrawer.classList.add('open');
    menuToggle.querySelector('button').setAttribute('aria-expanded', 'true');
  }

  function closeMenu() {
    isMenuOpen = false;
    menuDrawer.classList.remove('open');
    menuToggle.querySelector('button').setAttribute('aria-expanded', 'false');
    clearTimeout(aimTimeout);
    setActiveGroup(null);
  }

  // Open the drawer on mouseenter and close it on mouseleave, with a short
  // grace period so moving the pointer from the toggle button into the
  // drawer (or back) doesn't flicker it shut. No-op on touch devices.
  function attachHoverOpen(el) {
    el.addEventListener('mouseenter', function() {
      if (!hoverQuery.matches) return;
      if (hoverCloseTimeout) {
        clearTimeout(hoverCloseTimeout);
        hoverCloseTimeout = null;
      }
      if (!isMenuOpen) hoverOpenedAt = Date.now();
      openMenu();
    });

    el.addEventListener('mouseleave', function() {
      if (!hoverQuery.matches) return;
      if (hoverCloseTimeout) {
        clearTimeout(hoverCloseTimeout);
      }
      hoverCloseTimeout = setTimeout(closeMenu, DRAWER_CLOSE_DELAY);
    });
  }

  function toggleGroup(groupEl) {
    const isOpen = groupEl.classList.toggle('open');
    const toggleBtn = groupEl.querySelector('.drawer-menu-toggle');
    if (toggleBtn) {
      toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    }
  }

  // ---- Flyout submenus (mouse only) ----
  // Only one flyout shows at a time. While the pointer is moving toward the
  // open flyout we keep it open ("menu aim"), and only switch once the
  // pointer pauses on a row or moves some other way.

  function trackMouse(e) {
    mouseLocs.push({ x: e.clientX, y: e.clientY });
    if (mouseLocs.length > 3) mouseLocs.shift();
  }

  function setActiveGroup(groupEl) {
    if (activeGroup === groupEl) return;
    if (activeGroup) activeGroup.classList.remove('flyout-open');
    activeGroup = groupEl;
    if (activeGroup) activeGroup.classList.add('flyout-open');
  }

  function aimDelay() {
    if (!activeGroup) return 0;
    const flyout = activeGroup.querySelector('.drawer-submenu');
    const loc = mouseLocs[mouseLocs.length - 1];
    const prev = mouseLocs[0];
    if (!flyout || !loc || !prev) return 0;

    if (lastDelayLoc && loc.x === lastDelayLoc.x && loc.y === lastDelayLoc.y) {
      return 0;
    }

    const r = flyout.getBoundingClientRect();
    if (loc.x >= r.left) return 0;
    const upper = { x: r.left, y: r.top - AIM_TOLERANCE };
    const lower = { x: r.left, y: r.bottom + AIM_TOLERANCE };
    const slope = function(a, b) { return (b.y - a.y) / (b.x - a.x); };

    if (slope(loc, upper) < slope(prev, upper) &&
        slope(loc, lower) > slope(prev, lower)) {
      lastDelayLoc = loc;
      return AIM_DELAY;
    }
    lastDelayLoc = null;
    return 0;
  }

  function aimAt(groupEl) {
    clearTimeout(aimTimeout);
    if (groupEl === activeGroup) return;
    const delay = aimDelay();
    if (delay) {
      aimTimeout = setTimeout(function() { aimAt(groupEl); }, delay);
    } else {
      setActiveGroup(groupEl);
    }
  }

  function handleDrawerMouseover(e) {
    if (!hoverQuery.matches) return;
    if (e.target.closest('.drawer-submenu')) {
      clearTimeout(aimTimeout);
      return;
    }
    aimAt(e.target.closest('.drawer-menu-group'));
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
