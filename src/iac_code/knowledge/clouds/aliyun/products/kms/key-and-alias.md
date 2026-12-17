# KMS 密钥创建与别名绑定

选择 CMK 的用途、规格、保护级别与轮转策略，并用别名给密钥一个可读调用入口。返回[阿里云密钥管理服务 KMS](knowledge://clouds/aliyun/products/kms/kms.md)主入口。

## 何时采用

- 需要新 CMK 做数据加解密或签名验签时用 `ALIYUN::KMS::Key`；已有 CMK 继续使用时直接引用其 `KeyId`，不要为了引用而重建密钥。
- 需要可读调用入口时用 `ALIYUN::KMS::Alias` 给已有或同栈 CMK 绑定别名；别名不改变密钥本身，模板内依赖仍用 `KeyId`。

## 密钥设计

- `KeyUsage` 常见取值为 `ENCRYPT/DECRYPT`（数据加解密）或 `SIGN/VERIFY`（产生和验证数字签名），取值含斜杠。`KeySpec` 常见示例包括 `Aliyun_AES_256`、`Aliyun_SM4`、`RSA_2048`、`EC_P256`、`EC_P256K`、`EC_SM2`；`ProtectionLevel` 常见取值为 `SOFTWARE` 与 `HSM`。实际可用规格受实例与密码机能力影响，完整定义见 [ALIYUN::KMS::Key](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-key)。
- 在专属 KMS 实例内创建密钥时，用 `DKMSInstanceId` 传入实例 ID，属性名逐字如此。`Enable` 控制启用状态，`DeletionProtection` 是删除保护开关。
- 密钥级 `Policy` 是 JSON 策略，最大 32768 字节；它与实例级 `ALIYUN::KMS::Policy` 资源不是同一配置对象，字段与作用域不可互换。
- 返回属性只有 `KeyId`。同栈创建 Alias 或 Secret 时，用 `Fn::GetAtt` 引用 Key 的 `KeyId`；密钥 ID 参数可使用 AssociationProperty `ALIYUN::KMS::Key::KeyId`。

## 轮转与删除

- `EnableAutomaticRotation` 与 `RotationInterval` 是 `Properties` 下的平级字段，不存在嵌套轮转对象。`RotationInterval` 使用 `integer[unit]`，单位可用 `d`、`h`、`m`、`s`，范围 7～730 天；`7d` 与 `604800s` 等价。
- `PendingWindowInDays` 是 Key 的计划删除窗口，范围 7～30 天；这是密钥删除恢复字段，与 Secret 的恢复字段不可互套。

## 别名绑定

- `KeyId` 与 `AliasName` 必填；`AliasName` 必须以 `alias/` 开头，前缀后 1～255 字符。见 [ALIYUN::KMS::Alias](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-alias)。
- 绑定同栈密钥时用 `Fn::GetAtt` 引用 Key 的 `KeyId`；绑定已有密钥时传入已核实的 KeyId。别名可用于 Encrypt、GenerateDataKey、DescribeKey 等调用，但不能替代模板中的密钥 ID 引用。
- `ALIYUN::KMS::Alias` 没有 `Fn::GetAtt` 返回属性；需要输出密钥 ID时从 Key 资源取 `KeyId`，不要对 Alias 取属性。

## 易错边界

- `KeyUsage` 的 `ENCRYPT/DECRYPT` 是单个枚举值，`ENCRYPT_DECRYPT` 下划线变体未获官方支持。
- Key 的 `RotationInterval` 支持多单位，Secret 的同名字段只用秒后缀；配置前分别核对。
- 别名是额外调用入口，模板依赖、授权与输出仍以 `KeyId` 为准。
- 本页只整理模板侧选型、依赖与字段边界；密钥实际可用规格、地域支持、账号权限与部署结果须另行验证。
