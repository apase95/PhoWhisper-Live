FROM public.ecr.aws/lambda/python:3.12
COPY deploy/requirements-lambda.txt /tmp/requirements-lambda.txt
RUN pip install --no-cache-dir -r /tmp/requirements-lambda.txt
COPY src/phowhisper/ ${LAMBDA_TASK_ROOT}/phowhisper/
COPY deploy/artifacts/phowhisper-small.pt /opt/models/phowhisper-small.pt
COPY deploy/artifacts/phowhisper-small.pt.sha256 /opt/models/phowhisper-small.pt.sha256
RUN cd /opt/models && sha256sum -c phowhisper-small.pt.sha256
RUN python -c "import torch; from phowhisper.artifacts import verify_small_dims; verify_small_dims(torch.load('/opt/models/phowhisper-small.pt', map_location='cpu', weights_only=True)['dims'])"
ENV PHOWHISPER_MODEL_PATH=/opt/models/phowhisper-small.pt PHOWHISPER_DEVICE=cpu HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
CMD ["phowhisper.lambda_handler.handler"]
