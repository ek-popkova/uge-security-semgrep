FROM python:latest
ENV PAYMENT_API_TOKEN=***REMOVED***
ADD . /app
WORKDIR /app
RUN apt-get update && apt-get install -y curl
RUN pip install -r requirements.txt
EXPOSE 5000
CMD python app.py
