import { Container } from "./Container.jsx";

const clients = [
  { name: "Nexa Esports", logo: "/clients/nexa-esports.webp" },
  { name: "Aura Fashion", logo: "/clients/aura-fashion.webp" },
];

const Partner = () => (
  <section id="partner" className="original-partner bg-black text-white">
    <Container>
      <div className="partner-intro eyebrow">Brands I&apos;ve worked with</div>
      <div className="grid grid-cols-1 border-l border-t border-line sm:grid-cols-2">
        {clients.map(({ name, logo }) => (
          <article key={name} className="partner-card">
            <img src={logo} alt={`${name} logo`} className="mb-6 h-[120px] w-[213px] bg-white object-contain p-2" loading="lazy" />
            <p>{name}</p>
          </article>
        ))}
      </div>
    </Container>
  </section>
);

export default Partner;
