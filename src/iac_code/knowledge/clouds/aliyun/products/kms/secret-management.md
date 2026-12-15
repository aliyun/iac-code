# KMS 凭据托管与查询

把敏感值托管为 KMS 凭据，配置加密、轮转与删除恢复，并只以元数据方式查询。返回[阿里云密钥管理服务 KMS](knowledge://clouds/aliyun/products/kms/kms.md)主入口。

## 何时采用

- 数据库口令、账号凭据等敏感值需要集中托管、版本管理和自动轮转时，用 `ALIYUN::KMS::Secret`；非敏感配置不适合当作 KMS 凭据存储。
- 只需要凭据名称、ARN、轮转时间、加密密钥等元数据时，用 `DATASOURCE::KMS::Secret`；该数据源不返回凭据值。

## 创建凭据

- `SecretName`、`SecretData`、`VersionId` 必填；`VersionId` 是初始版本号，须在同一凭据内唯一。见 [ALIYUN::KMS::Secret](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-secret)。
- `SecretType` 常见示例包括 `Generic`、`Rds`、`RAMCredentials`、`ECS`；`SecretDataType` 常见示例为 `text` 与 `binary`。完整取值与类型专属字段见 [ALIYUN::KMS::Secret](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-secret)。
- `VersionStages` 最多 7 个版本状态标记；标记取值与默认标记见 [ALIYUN::KMS::Secret](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-secret)。
- `EncryptionKeyId` 可指定加密凭据值的 CMK：该 CMK 必须是对称密钥，且与凭据属于同一 KMS 实例；不指定时由系统创建的密钥保护。同栈创建时用 `Fn::GetAtt` 引用 Key 的 `KeyId`，加密约束见 [CreateSecret API](https://help.aliyun.com/zh/kms/key-management-service/developer-reference/api-kms-2016-01-20-createsecret)。
- 专属实例用 `DKMSInstanceId` 传实例 ID。`ALIYUN::KMS::Secret` 的返回属性只有 `SecretName` 和 `Arn`。

## 轮转与恢复

- 开启 `EnableAutomaticRotation` 时配置 `RotationInterval`：格式为 `integer[unit]`，单位仅支持 `s`（秒），如 `604800s` 表示 7 天；不要套用 Key 的多单位格式。
- 删除恢复由 `RecoveryWindowInDays` 与 `ForceDeleteWithoutRecovery` 控制；`RecoveryWindowInDays` 默认 30 天。它与 Key 的 `PendingWindowInDays` 是不同机制，字段不可互套。

## 安全输入与输出

- `SecretData` 来自 `NoEcho: true` 且无默认值的参数并用 `Ref` 引用：不硬编码、不设默认值、不写入 Description 或 Outputs。`NoEcho` 只表示查询资源栈时不返回参数值，不替代 RAM 授权或密钥访问控制；参数写法见 [ROS 参数与 AssociationProperty](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)。
- 栈输出只使用 `SecretName`、`Arn` 等元数据；凭据值不进入任何输出、描述或日志。

## 凭据查询

- `DATASOURCE::KMS::Secret` 的 `SecretName` 必填；`RefreshOptions` 可选，常见取值为 `Never` 与 `Always`，完整刷新行为见 [DATASOURCE::KMS::Secret](https://help.aliyun.com/zh/ros/developer-reference/datasource-kms-secret)。
- 返回元数据包括 `SecretName`、`Arn`、`Description`、`SecretType`、`AutomaticRotation`、`RotationInterval`、`LastRotationDate`、`NextRotationDate`、`CreateTime`、`UpdateTime`、`PlannedDeleteTime`、`DKMSInstanceId`、`EncryptionKeyId`、`ExtendedConfig`，不返回凭据值。
- 查询同栈新建的凭据时，用引用关系或 `DependsOn` 保证数据源在凭据创建后执行。

## 易错边界

- Secret 的 `RotationInterval` 只支持秒后缀；Key 的同名字段支持 `d`/`h`/`m`/`s`。
- 凭据删除恢复字段与 Key 的预删除窗口名称不同、机制不同，不得互相套用。
- 资源与数据源都不回显凭据值；模板侧只处理元数据。
- 本页只整理模板侧托管、输入与查询判断；凭据实际可用类型、权限与部署结果须另行验证。
