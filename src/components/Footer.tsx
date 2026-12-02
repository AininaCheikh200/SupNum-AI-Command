import { Link } from 'react-router-dom'
import { fr } from '../i18n/fr'
import { nationalTheme } from '../theme/national.config'

export function Footer() {
  return (
    <footer className="footer">
      <p>{fr.footer.demo}</p>
      <p>
        <Link to="/a-propos">{fr.footer.theme}</Link>
        <span aria-hidden="true"> · </span>
        {nationalTheme.placeholder ? `${nationalTheme.title} (placeholder)` : nationalTheme.title}
      </p>
    </footer>
  )
}
