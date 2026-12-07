DROP DATABASE IF EXISTS sistema_prestamos;
CREATE DATABASE sistema_prestamos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sistema_prestamos;

CREATE TABLE Usuario (
    idUsuario INT AUTO_INCREMENT PRIMARY KEY,
    nombreCompleto VARCHAR(120) NOT NULL,
    correoInstitucional VARCHAR(100) NOT NULL UNIQUE,
    passwordHash VARCHAR(255) NOT NULL,
    telefono VARCHAR(20) NULL,
    matricula VARCHAR(30) NULL UNIQUE,
    rol ENUM('solicitante', 'administrador') NOT NULL DEFAULT 'solicitante',
    estado ENUM('activo', 'suspendido') NOT NULL DEFAULT 'activo',
    fechaRegistro DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Recurso (
    idRecurso INT AUTO_INCREMENT PRIMARY KEY,
    codigoInventario VARCHAR(50) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    categoria ENUM('proyector', 'cable', 'laptop', 'audio') NOT NULL,
    marca VARCHAR(60) NOT NULL,
    modelo VARCHAR(60) NOT NULL,
    descripcion TEXT NULL,
    estado ENUM('disponible', 'prestado', 'en mantenimiento', 'extraviado') NOT NULL DEFAULT 'disponible'
);

CREATE TABLE Prestamo (
    idPrestamo INT AUTO_INCREMENT PRIMARY KEY,
    folio VARCHAR(20) NOT NULL UNIQUE,
    idUsuario INT NOT NULL,
    idAdministrador INT NOT NULL,
    idRecurso INT NOT NULL,
    fechaHoraSalida DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fechaHoraLimite DATETIME NOT NULL,
    fechaHoraDevolucion DATETIME NULL,
    observacionesRecepcion TEXT NULL,
    estado ENUM('activo', 'devuelto', 'vencido', 'cerrado por extravío') NOT NULL DEFAULT 'activo',
    FOREIGN KEY (idUsuario) REFERENCES Usuario(idUsuario) ON DELETE RESTRICT,
    FOREIGN KEY (idAdministrador) REFERENCES Usuario(idUsuario) ON DELETE RESTRICT,
    FOREIGN KEY (idRecurso) REFERENCES Recurso(idRecurso) ON DELETE RESTRICT
);

CREATE TABLE IncidenciaSancion (
    idIncidencia INT AUTO_INCREMENT PRIMARY KEY,
    idPrestamo INT NOT NULL,
    idUsuario INT NOT NULL,
    tipo ENUM('mora', 'daño físico', 'extravío') NOT NULL,
    descripcion TEXT NOT NULL,
    fechaRegistro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estadoSancion ENUM('pendiente', 'resuelta') NOT NULL DEFAULT 'pendiente',
    FOREIGN KEY (idPrestamo) REFERENCES Prestamo(idPrestamo) ON DELETE CASCADE,
    FOREIGN KEY (idUsuario) REFERENCES Usuario(idUsuario) ON DELETE CASCADE
);

INSERT INTO Recurso (codigoInventario, nombre, categoria, marca, modelo, descripcion, estado) VALUES
('E04', 'Laptop Institucional HP', 'laptop', 'HP', 'ProBook 450 G9', 'Core i5, 16GB RAM, SSD 512GB con cargador original', 'prestado'),
('E12', 'Proyector Aula Magna', 'proyector', 'Epson', 'PowerLite EB-S41', 'Proyector SVGA 3300 lúmenes con control remoto', 'prestado'),
('C01', 'Cable HDMI Alta Velocidad', 'cable', 'Steren', '206-905', 'Cable HDMI trenzado de 5 metros', 'prestado'),
('L01', 'Laptop Dell Latitude', 'laptop', 'Dell', 'Latitude 3420', 'Core i5, 8GB RAM, cargador incluido', 'disponible'),
('A01', 'Micrófono Inalámbrico', 'audio', 'Shure', 'BLX24/PG58', 'Sistema inalámbrico de mano con receptor', 'disponible'),
('P02', 'Proyector Portátil', 'proyector', 'BenQ', 'MS560', 'Proyector DLP 4000 lúmenes', 'en mantenimiento');
