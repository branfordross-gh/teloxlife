import * as THREE from 'three';

// We define the function in a way that it's immediately attached to the window
const initHeroAnimation = function() {
    console.log('Initializing 3D Sphere Animation...');
    const canvas = document.getElementById('hero-canvas');
    if (!canvas) {
        console.error('Hero canvas not found');
        return;
    }

    let renderer;
    try {
        renderer = new THREE.WebGLRenderer({
            canvas: canvas,
            alpha: true,
            antialias: true
        });
    } catch (e) {
        console.warn('WebGL not supported or context creation failed. 3D Animation disabled:', e);
        const container = document.getElementById('hero-canvas-container');
        if (container) {
            container.style.display = 'none';
        }
        return;
    }
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 1000);
    camera.position.z = 5;

    // Lighting
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
    scene.add(ambientLight);

    const pointLight = new THREE.PointLight(0xffffff, 2);
    pointLight.position.set(5, 5, 5);
    scene.add(pointLight);

    const goldLight = new THREE.PointLight(0xd4af37, 1.5);
    goldLight.position.set(-5, -2, 2);
    scene.add(goldLight);

    const loader = new THREE.TextureLoader();
    const logoTexture = loader.load('/static/logo.jpg');

    // THE 3D SPHERE
    // High detail sphere geometry
    const sphereGeo = new THREE.SphereGeometry(1.5, 64, 64);
    const sphereMat = new THREE.MeshStandardMaterial({
        map: logoTexture,
        metalness: 0.6,
        roughness: 0.2,
        transparent: true,
        opacity: 0.95,
        side: THREE.DoubleSide
    });
    const logoSphere = new THREE.Mesh(sphereGeo, sphereMat);
    scene.add(logoSphere);

    // Starfield - Enhanced for a "Starry Night" look
    const particlesGeometry = new THREE.BufferGeometry();
    const particlesCount = 1500; // Increased for a richer night sky
    const posArray = new Float32Array(particlesCount * 3);
    const colorArray = new Float32Array(particlesCount * 3);

    for(let i = 0; i < particlesCount; i++) {
        // Spread stars across a huge volume for depth
        posArray[i * 3] = (Math.random() - 0.5) * 40;
        posArray[i * 3 + 1] = (Math.random() - 0.5) * 40;
        posArray[i * 3 + 2] = (Math.random() - 0.5) * 40;

        // Mix of gold and white stars
        const isGold = Math.random() > 0.7;
        colorArray[i * 3] = isGold ? 0.83 : 1.0;     // R
        colorArray[i * 3 + 1] = isGold ? 0.68 : 1.0; // G
        colorArray[i * 3 + 2] = isGold ? 0.21 : 1.0; // B
    }
    particlesGeometry.setAttribute('position', new THREE.BufferAttribute(posArray, 3));
    particlesGeometry.setAttribute('color', new THREE.BufferAttribute(colorArray, 3));

    const particlesMaterial = new THREE.PointsMaterial({
        size: 0.015,
        vertexColors: true,
        transparent: true,
        opacity: 0.8,
        sizeAttenuation: true
    });
    const particlesMesh = new THREE.Points(particlesGeometry, particlesMaterial);
    scene.add(particlesMesh);

    // MULTI-DIRECTIONAL ROTATION (Slerp)
    let currentQuaternion = new THREE.Quaternion();
    let targetQuaternion = new THREE.Quaternion();

    function getRandomRotation() {
        return new THREE.Quaternion().setFromEuler(
            new THREE.Euler(
                (Math.random() - 0.5) * Math.PI,
                (Math.random() - 0.5) * Math.PI,
                (Math.random() - 0.5) * Math.PI
            )
        );
    }
    targetQuaternion.copy(getRandomRotation());

    function animate() {
        requestAnimationFrame(animate);

        // Smooth organic drift on multiple axes
        currentQuaternion.slerp(targetQuaternion, 0.005);
        logoSphere.quaternion.copy(currentQuaternion);

        particlesMesh.rotation.y += 0.0005;

        if (Math.random() > 0.99) {
            targetQuaternion.copy(getRandomRotation());
        }

        renderer.render(scene, camera);
    }

    window.addEventListener('resize', () => {
        const width = window.innerWidth;
        const height = window.innerHeight;
        renderer.setSize(width, height);
        camera.aspect = width / height;
        camera.updateProjectionMatrix();
    });

    animate();
};

// CRITICAL: Expose to window immediately so app.js can find it
window.initHeroAnimation = initHeroAnimation;
