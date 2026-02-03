const { useEffect, useState } = React;

const SECTION_LINKS = [
  { id: "hero", label: "Home" },
  { id: "about", label: "About" },
  { id: "projects", label: "Projects" },
  { id: "skills", label: "Skills" },
  { id: "contact", label: "Contact" }
];

const SKILL_LABELS = {
  languages: "Languages",
  frameworks: "Frameworks",
  datastores: "Datastores",
  cloud: "Cloud",
  tools: "Tools"
};

const THUMB_COLORS = ["#f26430", "#2a9d8f", "#577590", "#f6bd60"];

function formatLabel(key) {
  if (SKILL_LABELS[key]) {
    return SKILL_LABELS[key];
  }
  return key.charAt(0).toUpperCase() + key.slice(1);
}

function thumbStyle(index, offset = 0) {
  const color = THUMB_COLORS[(index + offset) % THUMB_COLORS.length];
  return { "--thumb-color": color };
}

function App() {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("loading");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const response = await fetch("/api/portfolio");
        if (!response.ok) {
          throw new Error("Request failed");
        }
        const payload = await response.json();
        if (active) {
          setData(payload);
          setStatus("ready");
        }
      } catch (error) {
        if (active) {
          setStatus("error");
        }
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  if (status === "loading") {
    return (
      <div className="loading-screen">
        <div className="loading-dot"></div>
        <p>Loading portfolio data...</p>
      </div>
    );
  }

  if (status === "error" || !data) {
    return (
      <div className="loading-screen">
        <h2>Unable to load portfolio</h2>
        <p className="error-text">Please check the API and refresh.</p>
      </div>
    );
  }

  const hero = data.hero || {};
  const about = data.about || {};
  const projects = data.projects || [];
  const skills = data.skills || {};
  const contact = data.contact || {};
  const featuredProjects = projects.filter((project) => project.featured);
  const otherProjects = projects.filter((project) => !project.featured);

  return (
    <div className="page">
      <header className="nav">
        <div className="container nav-inner">
          <div className="brand">
            <span className="brand-title">{hero.name || "Portfolio"}</span>
            <span className="brand-subtitle">{hero.title || ""}</span>
          </div>
          <div className="nav-links">
            {SECTION_LINKS.map((link) => (
              <a key={link.id} href={`#${link.id}`}>
                {link.label}
              </a>
            ))}
          </div>
          <a className="nav-cta" href={(hero.cta && hero.cta.href) || "#projects"}>
            {(hero.cta && hero.cta.label) || "View projects"}
          </a>
        </div>
      </header>

      <main>
        <section id="hero" className="section">
          <div className="container hero-grid">
            <div>
              <h1 className="hero-title">{hero.tagline || "Building reliable systems."}</h1>
              <p className="hero-tagline">
                {hero.name ? `${hero.name} — ${hero.title}` : hero.title}
              </p>
              <p>{hero.location}</p>
              <a className="hero-cta" href={(hero.cta && hero.cta.href) || "#projects"}>
                {(hero.cta && hero.cta.label) || "See projects"}
              </a>
            </div>
            <div className="hero-aside">
              <div className="hero-media">
                <div className="hero-media-header">
                  <span className="hero-media-kicker">Platform Snapshot</span>
                  <span className="hero-media-pill">Realtime</span>
                </div>
                <div className="hero-media-body">
                  <div className="hero-media-metric">
                    <span className="metric-label">Latency</span>
                    <span className="metric-value">82 ms</span>
                  </div>
                  <div className="hero-media-metric">
                    <span className="metric-label">Uptime</span>
                    <span className="metric-value">99.95%</span>
                  </div>
                </div>
                <div className="hero-media-bars">
                  <span></span>
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
              <div className="hero-card">
                <div className="hero-card-row">
                  <span className="hero-card-label">Location</span>
                  <span>{hero.location || contact.location || "Remote"}</span>
                </div>
                <div className="hero-card-row">
                  <span className="hero-card-label">Availability</span>
                  <span>{contact.availability || "Open to opportunities"}</span>
                </div>
                <div className="hero-card-row">
                  <span className="hero-card-label">Contact</span>
                  <span>{contact.email || "hello@example.com"}</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="about" className="section">
          <div className="container">
            <h2>About</h2>
            <p>{about.summary}</p>
            <ul className="highlight-list">
              {(about.highlights || []).map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        </section>

        <section id="projects" className="section">
          <div className="container">
            <h2>Projects</h2>
            <p>Selected work showcasing backend systems and platform tooling.</p>
            <div className="project-grid">
              {featuredProjects.map((project, index) => (
                <article key={project.id} className="project-card featured">
                  <div className="project-thumb" style={thumbStyle(index)}>
                    <div className="project-thumb-label">Service map</div>
                    <div className="project-thumb-lines">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                  </div>
                  <div className="badge">Featured</div>
                  <h3>{project.name}</h3>
                  <p>{project.description}</p>
                  <div className="stack">
                    {(project.stack || []).map((item) => (
                      <span key={item} className="chip">
                        {item}
                      </span>
                    ))}
                  </div>
                  <p>{project.impact}</p>
                  <div className="project-links">
                    {project.links && project.links.demo && (
                      <a href={project.links.demo} target="_blank" rel="noreferrer">
                        Live demo
                      </a>
                    )}
                    {project.links && project.links.repo && (
                      <a href={project.links.repo} target="_blank" rel="noreferrer">
                        Repository
                      </a>
                    )}
                  </div>
                </article>
              ))}
              {otherProjects.map((project, index) => (
                <article key={project.id} className="project-card">
                  <div className="project-thumb" style={thumbStyle(index, featuredProjects.length)}>
                    <div className="project-thumb-label">System view</div>
                    <div className="project-thumb-lines">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                  </div>
                  <h3>{project.name}</h3>
                  <p>{project.description}</p>
                  <div className="stack">
                    {(project.stack || []).map((item) => (
                      <span key={item} className="chip">
                        {item}
                      </span>
                    ))}
                  </div>
                  <p>{project.impact}</p>
                  <div className="project-links">
                    {project.links && project.links.demo && (
                      <a href={project.links.demo} target="_blank" rel="noreferrer">
                        Live demo
                      </a>
                    )}
                    {project.links && project.links.repo && (
                      <a href={project.links.repo} target="_blank" rel="noreferrer">
                        Repository
                      </a>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section id="skills" className="section">
          <div className="container">
            <h2>Skills</h2>
            <p>Tooling and technologies used to ship reliable backend platforms.</p>
            <div className="skills-grid">
              {Object.entries(skills).map(([key, items]) => (
                <div key={key} className="skill-card">
                  <h3>{formatLabel(key)}</h3>
                  <div className="skill-list">
                    {items.map((item) => (
                      <span key={item} className="chip">
                        {item}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section id="contact" className="section">
          <div className="container">
            <h2>Contact</h2>
            <p>Ready to collaborate on dependable platforms and data services.</p>
            <div className="contact-grid">
              <div className="contact-card">
                <h3>Reach out</h3>
                <p>
                  <a href={`mailto:${contact.email}`}>{contact.email}</a>
                </p>
                <p>
                  <a href={`tel:${contact.phone}`}>{contact.phone}</a>
                </p>
              </div>
              <div className="contact-card">
                <h3>Location</h3>
                <p>{contact.location}</p>
                <p>{contact.availability}</p>
              </div>
              <div className="contact-card">
                <h3>Social</h3>
                {contact.social && contact.social.github && (
                  <p>
                    <a href={contact.social.github} target="_blank" rel="noreferrer">
                      GitHub
                    </a>
                  </p>
                )}
                {contact.social && contact.social.linkedin && (
                  <p>
                    <a href={contact.social.linkedin} target="_blank" rel="noreferrer">
                      LinkedIn
                    </a>
                  </p>
                )}
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="footer">
        <div className="container">
          <p>Built with FastAPI and React. <a href="#hero">Back to top</a></p>
        </div>
      </footer>
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
