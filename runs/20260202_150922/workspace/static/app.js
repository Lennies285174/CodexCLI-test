const { useEffect, useMemo, useState } = React;

function LinkRow({ links, variant }) {
  if (!links || links.length === 0) return null;
  const className = variant ? `link-row ${variant}` : "link-row";
  return (
    <div className={className}>
      {links.map((link) => (
        <a
          key={link.url}
          className={variant === "secondary" ? "btn secondary" : "btn"}
          href={link.url}
          target="_blank"
          rel="noreferrer"
        >
          {link.label}
        </a>
      ))}
    </div>
  );
}

function TagRow({ items }) {
  if (!items || items.length === 0) return null;
  return (
    <div className="tag-row">
      {items.map((item) => (
        <span key={item} className="tag">
          {item}
        </span>
      ))}
    </div>
  );
}

function App() {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("loading");

  useEffect(() => {
    let active = true;
    fetch("/api/portfolio")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Failed to load portfolio data.");
        }
        return response.json();
      })
      .then((payload) => {
        if (!active) return;
        setData(payload);
        setStatus("ready");
      })
      .catch(() => {
        if (!active) return;
        setStatus("error");
      });

    return () => {
      active = false;
    };
  }, []);

  const featuredProjects = useMemo(() => {
    if (!data?.projects) return [];
    const featured = data.projects.filter((project) => project.featured);
    return featured.length ? featured : data.projects;
  }, [data]);

  if (status === "loading") {
    return (
      <div className="page">
        <p className="status" role="status" aria-live="polite">
          Loading portfolio...
        </p>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="page">
        <p className="status" role="status" aria-live="polite">
          Unable to load the portfolio data right now.
        </p>
      </div>
    );
  }

  return (
    <div className="page">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <header className="top-bar">
        <div className="brand">{data.hero.name}</div>
        <nav className="nav-links" aria-label="Primary">
          <a href="#about">About</a>
          <a href="#projects">Projects</a>
          <a href="#skills">Skills</a>
          <a href="#contact">Contact</a>
        </nav>
      </header>

      <main id="main-content" className="main-content" tabIndex={-1}>
        <header className="hero" aria-labelledby="hero-title">
          <div>
            <p className="eyebrow">Portfolio</p>
            <h1 id="hero-title">{data.hero.name}</h1>
            <p className="role">{data.hero.role}</p>
            <p className="tagline">{data.hero.tagline}</p>
            <p className="meta">{data.hero.location}</p>
            <LinkRow links={data.hero.links} />
          </div>
          <div className="hero-card">
            <h2 className="subsection-title">Fast highlights</h2>
            <p>{data.about.summary}</p>
            <ul className="highlight-list">
              {data.about.highlights.map((highlight) => (
                <li key={highlight}>{highlight}</li>
              ))}
            </ul>
          </div>
        </header>

        <section id="about" className="section" aria-labelledby="about-title">
          <h2 id="about-title" className="section-title">
            About
          </h2>
          <div className="card">
            <p>{data.about.summary}</p>
          </div>
        </section>

        <section
          id="projects"
          className="section"
          aria-labelledby="projects-title"
        >
          <h2 id="projects-title" className="section-title">
            Projects
          </h2>
          <div className="project-grid">
            {featuredProjects.map((project) => (
              <div key={project.title} className="card project-card">
                <h3>{project.title}</h3>
                <p>{project.description}</p>
                <TagRow items={project.stack} />
                <LinkRow links={project.links} variant="secondary" />
              </div>
            ))}
          </div>
        </section>

        <section id="skills" className="section" aria-labelledby="skills-title">
          <h2 id="skills-title" className="section-title">
            Skills
          </h2>
          <div className="skills-grid">
            {data.skills.map((group) => (
              <div key={group.category} className="card">
                <h3>{group.category}</h3>
                <div className="skill-item">
                  {group.items.map((item) => (
                    <span key={item} className="tag">
                      {item}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </section>

        <section
          id="contact"
          className="section"
          aria-labelledby="contact-title"
        >
          <h2 id="contact-title" className="section-title">
            Contact
          </h2>
          <div className="card contact-grid">
            <div className="info-block">
              <strong>Email</strong>
              <span>{data.contact.email}</span>
            </div>
            {data.contact.phone ? (
              <div className="info-block">
                <strong>Phone</strong>
                <span>{data.contact.phone}</span>
              </div>
            ) : null}
            <div className="info-block">
              <strong>Location</strong>
              <span>{data.contact.location}</span>
            </div>
            <div className="info-block">
              <strong>Availability</strong>
              <span>{data.contact.availability}</span>
            </div>
            <div className="info-block">
              <strong>Links</strong>
              <LinkRow links={data.contact.links} variant="secondary" />
            </div>
          </div>
        </section>
      </main>

      <footer className="footer">Built with React and FastAPI.</footer>
    </div>
  );
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
