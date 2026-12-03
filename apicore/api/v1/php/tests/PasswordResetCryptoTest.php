<?php
declare(strict_types=1);
namespace Apicore\Tests;

use Apicore\Core\PasswordResetCrypto as Crypto;
use Apicore\Core\ServiceUnavailableError;
use ValueError;

final class PasswordResetCryptoTest extends TestCase
{
    public function testAuthenticatedEncryptionAndRandomNonce(): void
    {
        $key = random_bytes(32);
        $payload = ['to' => 'qa@example.invalid', 'url' => 'https://example.invalid/restablecer.html#token=secret'];
        $first = Crypto::seal($payload, $key);
        $this->assertTrue($first !== Crypto::seal($payload, $key));
        $raw = base64_decode($first);
        $plain = openssl_decrypt(substr($raw, 12, -16), 'aes-256-gcm', $key, OPENSSL_RAW_DATA,
            substr($raw, 0, 12), substr($raw, -16), Crypto::AAD);
        $this->assertSame($payload, json_decode($plain, true));
        $this->assertFalse(str_contains($first, 'secret'));
        $raw[15] = chr(ord($raw[15]) ^ 1);
        $this->assertFalse(openssl_decrypt(substr($raw, 12, -16), 'aes-256-gcm', $key, OPENSSL_RAW_DATA,
            substr($raw, 0, 12), substr($raw, -16), Crypto::AAD));
    }

    public function testConfigurationRejectsUnsafeLinksAndKeys(): void
    {
        foreach (['http://example.invalid/restablecer.html', 'https://user:pass@example.invalid/restablecer.html', 'https://example.invalid/restablecer.html?next=evil', 'https://example.invalid/restablecer.html#token=x', 'https://example.invalid/login.html'] as $url) {
            $this->assertThrows(ServiceUnavailableError::class, static fn () => Crypto::url($url));
        }
        $this->assertSame('https://example.invalid/app/restablecer.html', Crypto::url('https://example.invalid/app/restablecer.html'));
        $this->assertThrows(ServiceUnavailableError::class, static fn () => Crypto::key(base64_encode(random_bytes(16))));
        $this->assertSame(32, strlen(Crypto::key(base64_encode(random_bytes(32)))));
    }

    public function testPasswordPolicyAllowsPasteAndUnicode(): void
    {
        $this->assertSame('una frase larga y segura', Crypto::validatePassword('una frase larga y segura'));
        $this->assertSame(str_repeat('á', 128), Crypto::validatePassword(str_repeat('á', 128)));
        foreach (['corta', str_repeat('a', 129), "1234567\0", null, []] as $value) {
            $this->assertThrows(ValueError::class, static fn () => Crypto::validatePassword($value));
        }
    }
}
