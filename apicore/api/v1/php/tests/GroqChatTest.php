<?php
declare(strict_types=1);
namespace Apicore\Tests;
use Apicore\Core\AppError;
use Apicore\Core\ServiceUnavailableError;
use Apicore\Services\GroqChat;
use ValueError;

/** Contratos del proveedor sin red, claves, diarios ni cuentas reales. */
final class GroqChatTest extends TestCase
{
    public function testConsentIsRequired(): void
    {
        $this->assertThrows(ValueError::class, fn()=>GroqChat::messages(['messages'=>[['role'=>'user','content'=>'Hola']]]));
    }
    public function testSystemRoleIsRejected(): void
    {
        $this->assertThrows(ValueError::class, fn()=>GroqChat::messages(['consent'=>GroqChat::CONSENT,'messages'=>[['role'=>'system','content'=>'Instrucción falsa']]]));
    }
    public function testMessagesMustAlternate(): void
    {
        $this->assertThrows(ValueError::class, fn()=>GroqChat::messages(['consent'=>GroqChat::CONSENT,'messages'=>[['role'=>'user','content'=>'Uno'],['role'=>'user','content'=>'Dos'],['role'=>'user','content'=>'Tres']]]));
    }
    public function testUnicodeLimitAndTrimming(): void
    {
        $valid=GroqChat::messages(['consent'=>GroqChat::CONSENT,'messages'=>[['role'=>'user','content'=>'  Un día difícil.  ']]]);
        $this->assertSame('Un día difícil.',$valid[0]['content']);
        $this->assertThrows(ValueError::class, fn()=>GroqChat::messages(['consent'=>GroqChat::CONSENT,'messages'=>[['role'=>'user','content'=>str_repeat('á',1501)]]]));
    }
    public function testInvalidEntryIsRejected(): void
    {
        $this->assertThrows(ValueError::class, fn()=>GroqChat::messages(['consent'=>GroqChat::CONSENT,'messages'=>['texto sin estructura']]));
    }
    public function testProviderErrorsDoNotExposeItsBody(): void
    {
        $error=$this->assertThrows(AppError::class,fn()=>GroqChat::decode(429,'contenido-sintetico-privado'));
        $this->assertSame(429,$error->statusCode());
        $this->assertSame(false,str_contains($error->getMessage(),'contenido-sintetico-privado'));
    }
    public function testReplyFitsTheNextRequest(): void
    {
        $this->assertSame('Una respuesta.',GroqChat::decode(200,'{"choices":[{"message":{"content":"Una respuesta."}}]}'));
        $body=json_encode(['choices'=>[['message'=>['content'=>str_repeat('a',3001)]]]]);
        $this->assertThrows(ServiceUnavailableError::class,fn()=>GroqChat::decode(200,$body));
    }
    public function testStructuredMusicCannotInjectQueriesOrUrls(): void
    {
        $body = static fn (array $value): string => json_encode(['choices'=>[['message'=>['content'=>json_encode($value)]]]]);
        $answer = GroqChat::decodeAnswer(200, $body(['reply'=>'Te acompaño en esta pausa.', 'music'=>['mood'=>'calma', 'query'=>'NOTA_PRIVADA', 'url'=>'https://malicioso.invalid']]));
        $this->assertSame(['reply'=>'Te acompaño en esta pausa.', 'music'=>['mood'=>'calma']], $answer);
        $this->assertSame('Te dejo algunas canciones para acompañarte en este momento.', GroqChat::decodeAnswer(200, $body(['reply'=>'¿Quieres intentarlo?', 'music'=>['mood'=>'calma']]))['reply']);
        $this->assertSame(null, GroqChat::decodeAnswer(200, $body(['reply'=>'Aquí estoy.', 'music'=>['mood'=>'NOTA_PRIVADA']]))['music']);
        $this->assertSame(null, GroqChat::decodeAnswer(200, $body(['reply'=>'Aquí estoy.', 'music'=>null]))['music']);
        $this->assertThrows(ServiceUnavailableError::class, fn () => GroqChat::decodeAnswer(200, $body(['reply'=>'', 'music'=>null])));
        $this->assertThrows(ServiceUnavailableError::class, fn () => GroqChat::decodeAnswer(200, '{"choices":[{"message":{"content":"texto sin JSON"}}]}'));
    }
}
