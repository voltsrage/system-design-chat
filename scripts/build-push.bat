@echo off
REM Configuration
SET REGISTRY=registry-host
SET IMAGE_NAME=image-name
SET VERSION=%1
IF "%VERSION%"=="" SET VERSION=latest

REM Get script directory and project root
SET SCRIPT_DIR=%~dp0
SET PROJECT_ROOT=%SCRIPT_DIR%..

REM Change to project root
cd /d %PROJECT_ROOT%

REM Build the image
echo Building Docker image...
docker build -t %IMAGE_NAME%:%VERSION% .

REM Tag for registry
echo Tagging image for registry...
docker tag %IMAGE_NAME%:%VERSION% %REGISTRY%/%IMAGE_NAME%:%VERSION%

REM Push to registry
echo Pushing to registry...
docker push %REGISTRY%/%IMAGE_NAME%:%VERSION%

echo Successfully pushed %REGISTRY%/%IMAGE_NAME%:%VERSION%