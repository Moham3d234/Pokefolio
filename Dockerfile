From python:3.12-slim 
#small python image  to keep container light
WORKDIR /myapp
COPY . /myapp
RUN pip install --no-cache-dir -r requirements.txt
#cloud run sends traffic to 8080 and EXPOSE only documents the port.
EXPOSE 8080
CMD ["python", "app.py"]