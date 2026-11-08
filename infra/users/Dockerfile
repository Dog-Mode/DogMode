FROM postgres:17-alpine
ADD https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem /opt/rds-ca-bundle.pem
RUN chmod 0444 /opt/rds-ca-bundle.pem
COPY bootstrap.sh bootstrap.sql verify.sql /opt/bootstrap/
COPY --from=gateway /migrations/001_application_users.sql /opt/bootstrap/migrations/001_application_users.sql
USER postgres
ENTRYPOINT ["/bin/sh", "/opt/bootstrap/bootstrap.sh"]
