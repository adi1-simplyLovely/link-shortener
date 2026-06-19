#!/bin/bash

# Deployment script for Link Shortener

# Load environment variables
if [ -f .env.prod ]; then
    export $(cat .env.prod | xargs)
else
    echo ".env.prod file not found! Please create it from .env.example"
    exit 1
fi

# Pull the latest images
docker-compose -f docker-compose.prod.yml pull

# Start the services in detached mode
docker-compose -f docker-compose.prod.yml up -d --remove-orphans

echo "Deployment complete! Check logs with: docker-compose -f docker-compose.prod.yml logs -f"
