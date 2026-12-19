/* Yemen Code | Futuristic UI Interactions & Subtle Parallax */
document.addEventListener("DOMContentLoaded", function () {
  if (window.lucide) {
    lucide.createIcons();
  }

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Floating navbar scroll state
  const headerWrap = document.getElementById("yc-header-wrap");
  if (headerWrap) {
    const onScroll = () => headerWrap.classList.toggle("scrolled", window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // Mobile menu toggle
  const mobileBtn = document.getElementById("yc-mobile-toggle");
  const navLinks = document.getElementById("yc-nav-links");
  if (mobileBtn && navLinks) {
    mobileBtn.addEventListener("click", () => {
      navLinks.classList.toggle("open");
    });
  }

  // Admin sidebar toggle (mobile)
  const admToggle = document.getElementById("adm-sidebar-toggle");
  const admSidebar = document.getElementById("adm-sidebar");
  if (admToggle && admSidebar) {
    admToggle.addEventListener("click", () => {
      admSidebar.classList.toggle("open");
    });
  }

  // FAQ accordion
  document.querySelectorAll(".yc-faq-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = btn.closest(".yc-faq-item");
      const isOpen = item.classList.contains("open");
      document.querySelectorAll(".yc-faq-item.open").forEach((el) => el.classList.remove("open"));
      if (!isOpen) item.classList.add("open");
    });
  });

  // Product image gallery switcher
  const mainImg = document.getElementById("yc-gallery-main");
  if (mainImg) {
    document.querySelectorAll(".yc-gallery-thumb").forEach((thumb) => {
      thumb.addEventListener("click", () => {
        const src = thumb.getAttribute("data-src");
        if (src) mainImg.src = src;
        document.querySelectorAll(".yc-gallery-thumb").forEach((t) => t.classList.remove("active"));
        thumb.classList.add("active");
      });
    });
  }

  // Project Screenshots Lightbox
  const lightbox = document.getElementById("yc-lightbox");
  const shotCards = Array.from(document.querySelectorAll(".yc-shot-card[data-full]"));
  if (lightbox && shotCards.length) {
    const lbImg = document.getElementById("yc-lb-img");
    const lbTitle = document.getElementById("yc-lb-title");
    const lbCaption = document.getElementById("yc-lb-caption");
    let currentIdx = 0;

    function showShot(idx) {
      currentIdx = (idx + shotCards.length) % shotCards.length;
      const el = shotCards[currentIdx];
      lbImg.src = el.getAttribute("data-full");
      lbTitle.textContent = el.getAttribute("data-title") || "";
      lbCaption.textContent = el.getAttribute("data-caption") || "";
      lightbox.classList.add("open");
      document.body.style.overflow = "hidden";
    }

    function closeLb() {
      lightbox.classList.remove("open");
      document.body.style.overflow = "";
    }

    shotCards.forEach((card, i) => card.addEventListener("click", () => showShot(i)));
    lightbox.querySelector(".yc-lb-close")?.addEventListener("click", closeLb);
    lightbox.querySelector(".yc-lb-prev")?.addEventListener("click", () => showShot(currentIdx - 1));
    lightbox.querySelector(".yc-lb-next")?.addEventListener("click", () => showShot(currentIdx + 1));
    lightbox.addEventListener("click", (e) => {
      if (e.target === lightbox) closeLb();
    });
    document.addEventListener("keydown", (e) => {
      if (!lightbox.classList.contains("open")) return;
      if (e.key === "Escape") closeLb();
      if (e.key === "ArrowRight") showShot(currentIdx - 1);
      if (e.key === "ArrowLeft") showShot(currentIdx + 1);
    });
  }

  // Subtle pointer parallax on the Hero 3D orbital core
  const orbCore = document.getElementById("yc-orb-core");
  const heroStage = document.querySelector(".yc-hero-cinematic");
  if (orbCore && heroStage && !reducedMotion && window.innerWidth > 900) {
    heroStage.addEventListener("pointermove", (e) => {
      const rect = heroStage.getBoundingClientRect();
      const nx = (e.clientX - rect.left) / rect.width - 0.5;
      const ny = (e.clientY - rect.top) / rect.height - 0.5;
      orbCore.style.transform = `translate3d(${nx * 24}px, ${ny * 18}px, 0)`;
    }, { passive: true });
    heroStage.addEventListener("pointerleave", () => {
      orbCore.style.transform = "translate3d(0, 0, 0)";
    });
  }

  // Scroll reveal animation
  const reveals = document.querySelectorAll(".yc-reveal");
  if (!reducedMotion && "IntersectionObserver" in window && reveals.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08 }
    );
    reveals.forEach((el) => observer.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("visible"));
  }
});
