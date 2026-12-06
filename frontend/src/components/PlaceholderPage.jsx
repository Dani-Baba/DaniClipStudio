
import EmptyState from './EmptyState'

export default function PlaceholderPage({ title, description }) {
  return (
    <div className="page-content">
      <section className="page-title-row">
        <div>
          <span className="eyebrow">DANICLIP STUDIO</span>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
      </section>

      <section className="content-panel">
        <EmptyState
          title={`${title} is being built`}
          description="This workspace will be connected to its real functionality in the upcoming development steps."
        />
      </section>
    </div>
  )
}
