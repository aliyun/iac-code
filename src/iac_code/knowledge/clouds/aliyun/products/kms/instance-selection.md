# KMS 实例创建、复用与查询

判断何时购买专属 KMS 实例、何时复用已有实例，以及如何把实例 ID 与网络元数据传给下游资源。返回[阿里云密钥管理服务 KMS](knowledge://clouds/aliyun/products/kms/kms.md)主入口。

## 何时采用

- 需要独立规格、容量、网络绑定或实例级访问控制时，用 `ALIYUN::KMS::Instance` 创建专属实例。
- 已有实例且只把它作为作用域时，不创建实例资源：Key 与 Secret 用 `DKMSInstanceId` 传实例 ID，Policy 用 `KmsInstanceId` 指定作用域。
- 已有实例还需要 VPC、交换机、可用区、规格、密钥/凭据数量等元数据时，用 `DATASOURCE::KMS::Instance` 查询。该数据源只按 `InstanceId` 查询；只有实例名称时先在外部取得 ID。

## 创建实例的条件

- `ProductVersion` 必填，常见示例包括 `software`、`software-small`、`hardware`、`hardware-small`；完整取值与套餐含义见 [ALIYUN::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-instance)。
- 绑定网络时配置 `Connection`：指定后 `VpcId`、`VSwitchIds`、`ZoneIds` 均必填；列表数量上限以官方资源文档为准，创建前同时确认 VPC、交换机与可用区可用。
- `InstanceChargeType` 常见示例为 `Subscription`。选择 `Subscription` 时，`KeyNum`、`SecretNum`、`VpcNum` 成为必填；`RenewStatus=AutoRenewal` 时必须指定 `RenewPeriod`。容量、付费与续费字段按同一实例方案成套核对；完整定义见 [ALIYUN::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kms-instance)。
- `ALIYUN::KMS::Instance` 的返回属性只有 `InstanceId`。同栈创建后，用 `Fn::GetAtt` 取该值传给 `ALIYUN::KMS::Key.DKMSInstanceId`、`ALIYUN::KMS::Secret.DKMSInstanceId` 或 `ALIYUN::KMS::Policy.KmsInstanceId`。

## 复用与查询

- `DATASOURCE::KMS::Instance` 的 `InstanceId` 必填；`RefreshOptions` 可选，有效值为 `Never`（默认值）与 `Always`：`Never` 在资源栈更新时从不重新查询数据源，各 `Fn::GetAtt` 输出保持既有旧值；`Always` 在每次资源栈更新时重新查询并刷新全部返回元数据。官方定义见 [DATASOURCE::KMS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-kms-instance)。
- 刷新策略按“元数据会不会在栈外变化、是否被下游引用”判断：实例在栈外发生规格扩容（`Spec`）、密钥/凭据容量调整（`KeyNum`、`SecretNum`）或 VPC、交换机、可用区重新绑定（`VpcId`、`VswitchIds`、`ZoneIds`），且下游资源或栈输出通过 `Fn::GetAtt` 引用这些元数据时，设 `RefreshOptions: Always`，否则默认不刷新会让下游持续引用过期的规格、容量与网络绑定。即使设为 `Always`，栈外变更也要等到下一次栈更新才同步，不是实时感知。
- 元数据稳定，或实例仅作固定作用域（数据源只取 `InstanceId` 传给 Key、Secret、Policy）时，保留默认 `Never` 即可。刷新策略只决定资源栈更新时是否重新查询：它不是创建或查询失败的重试开关，设为 `Always` 也只是重新查询，不会修改实例。
- 可用 `Fn::GetAtt` 读取 `CreateTime`、`InstanceId`、`InstanceName`、`KeyNum`、`SecretNum`、`Spec`、`VpcId`、`VpcNum`、`VswitchIds`、`ZoneIds`。不要从实例资源上读取这些元数据；实例资源只返回 `InstanceId`。
- 同栈先建实例再查询时，把实例返回的 `InstanceId` 作为数据源查询条件，并用引用关系或 `DependsOn` 保证查询发生在创建之后。
- 实例 ID 参数可使用 AssociationProperty `ALIYUN::KMS::Instance::InstanceId`；参数通用规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 易错边界

- 复用已有实例时不要再创建 `ALIYUN::KMS::Instance`，避免重复购买和引用 ID 不一致。
- 属性名逐字区分：Key、Secret 的专属实例字段是 `DKMSInstanceId`，Policy 的作用域字段是 `KmsInstanceId`，数据源查询条件是 `InstanceId`；不得互相改写。
- 数据源只读，不创建或变更实例。默认 `Never` 下栈更新后输出仍是旧元数据，这是预期行为，不是查询故障；创建失败应从参数、权限与实例状态排查，不要试图靠改 `RefreshOptions` 解决。
- `ALIYUN::KMS::NetworkRule` 约束应用访问来源，不替代实例 `Connection` 的 VPC/交换机绑定，两者用途不同。
- 本页只提供模板侧选择与字段判断；实例库存、账号权限、地域可用性、计费结果与运行时健康须在变更前另行验证。
