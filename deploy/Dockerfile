FROM public.ecr.aws/lambda/python:3.12
COPY deploy/requirements-lambda.txt /tmp/requirements-lambda.txt
RUN pip install --no-cache-dir -r /tmp/requirements-lambda.txt
COPY src/phowhisper/ ${LAMBDA_TASK_ROOT}/phowhisper/
COPY deploy/artifacts/ct2-small/ /opt/models/ct2-small/
COPY deploy/artifacts/ct2-small.sha256 /opt/models/ct2-small.sha256
RUN cd /opt/models/ct2-small && sha256sum -c ../ct2-small.sha256
RUN test -s /opt/models/ct2-small/model.bin && test -s /opt/models/ct2-small/config.json && test -s /opt/models/ct2-small/tokenizer.json && test -s /opt/models/ct2-small/preprocessor_config.json
ENV PHOWHISPER_CT2_MODEL_PATH=/opt/models/ct2-small PHOWHISPER_DEVICE=cpu PHOWHISPER_COMPUTE_TYPE=int8 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
CMD ["phowhisper.lambda_handler.handler"]
