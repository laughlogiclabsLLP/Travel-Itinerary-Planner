import { Route, Routes } from 'react-router-dom'
import Home from './routes/Home.tsx'
import About from './routes/About.tsx'
import Contact from './routes/Contact.tsx'
import Login from './routes/Login.tsx'
import Register from './routes/Register.tsx'
import NotFound from './routes/NotFound.tsx'
import { AppShell } from './components/AppShell'

export default function App() {
  return (
    <AppShell><Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/about" element={<About />} />
      <Route path="/contact" element={<Contact />} />
      <Route path="*" element={<NotFound />} />
    </Routes></AppShell>
  )
}
