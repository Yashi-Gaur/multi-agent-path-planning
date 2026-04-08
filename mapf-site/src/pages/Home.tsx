import MAPFVisualizer from '../components/MAPFVisualizer'
import './Home.css'

export default function Home() {
  return (
    <div className="home">
      <div className="home__header">
        <div className="home__header-meta">
          <span className="home__tag">// interactive demo</span>
        </div>
        <h1 className="home__title">
          Multi-Agent<br />Path Finding
        </h1>
        <p className="home__subtitle">
          Draw a map, place agents and goals, run the solver.
        </p>
      </div>
      <div className="home__visualizer">
        <MAPFVisualizer />
      </div>
    </div>
  )
}