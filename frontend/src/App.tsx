import { Route, Routes } from 'react-router-dom'
import HealthStatus from './components/HealthStatus'

export default function App() {
  return (
    <>
      <h1>TRACT</h1>
      <Routes>
        <Route path="/" element={<HealthStatus />} />
      </Routes>
    </>
  )
}
