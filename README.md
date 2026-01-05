# Real Estate Website - Odoo Module

A modern real estate website built as a custom Odoo module with beautiful property listings, search functionality, and agent profiles.

## Features

- 🏠 **Property Listings**: Browse available properties for sale and rent
- 🔍 **Advanced Search**: Filter by type, bedrooms, price range, and location
- 📸 **Property Details**: Detailed property pages with image galleries
- 👥 **Agent Profiles**: Meet our real estate agents
- 📱 **Responsive Design**: Works perfectly on all devices
- 🎨 **Modern UI**: Built with Bootstrap 5 and custom CSS

## Module Structure

```
custom-addons/estate/
├── __init__.py
├── __manifest__.py
├── controllers/          # Website routes and logic
├── models/              # Property, Agent, Type models
├── views/               # Backend views
├── templates/           # Frontend QWeb templates
├── static/
│   └── src/
│       └── css/         # Custom styling
├── security/            # Access rights
└── data/                # Demo data
```

## Deployment on Odoo.sh

1. **Push this repository to GitHub**
2. **Go to [Odoo.sh](https://www.odoo.sh/)**
3. **Create a new project** and connect your GitHub repository
4. **Odoo.sh will automatically**:
   - Deploy Odoo 17
   - Install your custom module
   - Set up database and environment
   - Provide you with a live URL

## Local Development

If running locally:

```bash
# Install dependencies
pip install -r requirements.txt

# Start Odoo
python odoo-bin -c odoo.conf -u estate

# Access at http://localhost:8069
```

## Technologies Used

- **Backend**: Odoo 17, Python 3.13
- **Frontend**: QWeb Templates, Bootstrap 5, CSS3
- **Database**: PostgreSQL
- **Icons**: Font Awesome

## License

This is a custom Odoo module for portfolio demonstration purposes.

## Author

Created for real estate portfolio demonstration.
