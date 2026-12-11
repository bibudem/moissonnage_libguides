// Signature des versions de Moissonneur de LibGuides, avec la clé de signature de Portulan.
//
// La clé privée est dans la Secure Enclave du Mac et n'en sort jamais (CryptoKit, SecureEnclave.P256.Signing).
// Elle a été créée par Portulan (outils/signature/signer.swift du répertoire GitHub de Portulan).
// Différence avec Portulan : la signature est au format DER et la clé publique au format PEM,
// pour une vérification par openssl, sans autre outil.
//
// Usage, dans le dossier du projet :
//   swift outils/signer.swift cle-publique                   affiche la clé publique de ce Mac (PEM)
//   swift outils/signer.swift signer FICHIER SIGNATURE       écrit la signature du fichier, vérifiée avant
// Vérification : openssl dgst -sha256 -verify CLE.pem -signature SIGNATURE FICHIER
// Exige les outils de développement d'Apple (xcode-select --install) et la clé de Portulan sur ce Mac.
import CryptoKit
import Foundation

let fichierCle = ("~/Library/Application Support/Portulan/cle-signature.bin" as NSString).expandingTildeInPath

func arreter(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(1)
}

func lireCle() throws -> SecureEnclave.P256.Signing.PrivateKey {
    guard FileManager.default.fileExists(atPath: fichierCle) else {
        arreter("Aucune clé de signature sur ce Mac (\(fichierCle)). La créer avec le signataire de Portulan.")
    }
    return try SecureEnclave.P256.Signing.PrivateKey(dataRepresentation: Data(contentsOf: URL(fileURLWithPath: fichierCle)))
}

let arguments = CommandLine.arguments
guard arguments.count >= 2 else { arreter("Commandes : cle-publique, signer FICHIER SIGNATURE.") }
do {
    switch arguments[1] {
    case "cle-publique":
        print(try lireCle().publicKey.pemRepresentation)
    case "signer":
        guard arguments.count == 4 else { arreter("Usage : swift outils/signer.swift signer FICHIER SIGNATURE") }
        let cle = try lireCle()
        let donnees = try Data(contentsOf: URL(fileURLWithPath: arguments[2]))
        let signature = try cle.signature(for: donnees)  // ECDSA P-256 sur SHA-256
        guard cle.publicKey.isValidSignature(signature, for: donnees) else { arreter("Signature invalide.") }
        try signature.derRepresentation.write(to: URL(fileURLWithPath: arguments[3]))
    default:
        arreter("Commande inconnue : \(arguments[1]). Commandes : cle-publique, signer FICHIER SIGNATURE.")
    }
} catch {
    arreter("Erreur : \(error.localizedDescription)")
}
