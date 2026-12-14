# 阿里云密钥管理服务 KMS

阿里云密钥管理服务 KMS 是一站式密钥管理和数据加密服务平台，也是一站式凭据安全管理平台，用于集中托管客户主密钥（CMK）、管理凭据版本与轮转，并为专属 KMS 实例提供网络与应用级访问控制。适合集中保护数据加密密钥、避免把数据库口令等应用凭据写入代码或模板的场景；非敏感配置不需要使用 KMS。产品定位见[密钥管理服务](https://help.aliyun.com/zh/kms/)与[什么是密钥管理服务](https://help.aliyun.com/zh/kms/key-management-service/product-overview/what-is-key-management-service-1)。

## 核心选型

- 需要独立规格、容量、网络绑定或实例级访问控制时，创建 `ALIYUN::KMS::Instance`；已有实例只作作用域时直接引用实例 ID，还需要实例元数据时用 `DATASOURCE::KMS::Instance` 查询。查询返回的 `KeyNum`、`SecretNum`、`VpcNum` 是规格容量上限，不是已用量或剩余量；复用实例继续创建密钥/凭据、决定扩容或新购前须另行核对实际占用，判断规则见 [KMS 实例创建、复用与查询](knowledge://clouds/aliyun/products/kms/instance-selection.md)。
- 创建并管理 CMK 用 `ALIYUN::KMS::Key`；为已有或同栈 CMK 绑定可读调用入口用 `ALIYUN::KMS::Alias`，模板内依赖仍以 `KeyId` 为准。见 [KMS 密钥创建与别名绑定](knowledge://clouds/aliyun/products/kms/key-and-alias.md)。
- 托管数据库口令、账号凭据等敏感值用 `ALIYUN::KMS::Secret`；只读查询凭据元数据用 `DATASOURCE::KMS::Secret`，两者都不返回凭据值。见 [KMS 凭据托管与查询](knowledge://clouds/aliyun/products/kms/secret-management.md)。
- 为专属 KMS 实例限制私网访问来源，先建 `ALIYUN::KMS::NetworkRule`，再用 `ALIYUN::KMS::Policy` 按密钥、凭据授权应用访问。见 [KMS 实例级网络与应用授权](knowledge://clouds/aliyun/products/kms/network-access-policy.md)。

## 关键判断

- 复用已有资源与同栈创建分别决策：复用时由调用方提供并核实 ID，不为引用而重建资源；同栈创建时用返回属性、属性引用或 `DependsOn` 表达依赖。各资源的字段与输出见对应专题。
- `DATASOURCE::KMS::Instance` 与 `DATASOURCE::KMS::Secret` 只读，不创建或变更资源；实例元数据可能在栈外变化且被下游资源或输出引用时，把实例数据源 `RefreshOptions` 设为 `Always`，元数据稳定或实例仅作固定作用域时保留默认 `Never`。刷新语义、判断条件与同栈查询顺序见 [KMS 实例创建、复用与查询](knowledge://clouds/aliyun/products/kms/instance-selection.md)。
- Key 与 Secret 存在同名字段但约束不同；实例作用域字段也因资源而异。不要跨资源套用轮转、删除恢复或实例 ID 字段，具体差异见对应专题。
- 凭据值不得硬编码、设默认值或进入 Description 与 Outputs；KMS 输出只暴露密钥 ID、凭据名称、ARN、实例元数据等非敏感标识，并遵循最小暴露原则。
- 未覆盖字段或取值以对应官方 ROS 资源文档为准，不凭 API、SDK 或字段名推断 ROS 属性名与层级。通用模板写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
