# 规划企业实例与存储

返回[容器镜像服务 ACR 企业版主入口](knowledge://clouds/aliyun/products/cr/cr.md)。

## 何时采用

- 随栈创建企业实例：需要独立企业版实例（实例级隔离、专属规格、企业分发与 VPC 内网访问）或需要把实例纳入栈生命周期时，按用户指定、计费方式与目标 schema 选择 `ALIYUN::CR::Instance` 或 `ALIYUN::CR::InstanceV2`；创建后用 `Fn::GetAtt` 取 `InstanceId`，供命名空间、仓库和 VPC 绑定引用。两类资源字段集合不同，不能互相替换，也不要根据逻辑 ID 或 API 动作名改写资源类型。
- 复用已有企业实例：不在模板中创建实例资源，实例 ID 声明为输入参数，供命名空间、仓库与 VPC 绑定引用；已有实例参数可使用 `AssociationProperty: ALIYUN::CR::Instance::InstanceId`，前缀是 `ALIYUN::CR::Instance`，不是 `InstanceV2`。
- 只读查询已有实例：使用 `DATASOURCE::CR::Instance`。数据源只查询，不创建或变更实例；适合把已有实例属性带入同一栈或输出给下游使用，不要为了查询元数据而重复创建企业实例。
- 默认 OSS 存储：适合不需要自带存储空间的实例；显式选择默认存储时，`ALIYUN::CR::InstanceV2` 的 `Properties.DefaultOssBucket` 写 `true`，实例使用服务默认存储空间，无需提供自定义 Bucket。
- 自定义 OSS 存储：适合要求使用自有存储空间的实例；`Properties.DefaultOssBucket` 写 `false`，并通过 `Properties.CustomOssBucket` 指定存储空间名称，此时后者为条件必填。
- 创建前由部署方确认目标地域的可售规格、付费方式、额度与 OSS 存储条件；本页只做模板层面的字段与条件判断。

## 依赖与输出

- 下游命名空间、仓库、VPC 绑定都依赖同一个企业实例 ID：同栈新建时引用实例资源的 `InstanceId` 返回值，复用时引用同一个输入参数，避免同栈混用两个实例。
- `ALIYUN::CR::Instance` 与 `DATASOURCE::CR::Instance` 可引用输出：`CreateTime`、`InstanceId`、`InstanceName`、`InstanceSpecification`、`ModifiedTime`、`ResourceGroupId`（[Instance schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instance)、[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cr-instance)）。
- `ALIYUN::CR::InstanceV2` 可引用输出：`InstanceId`（[InstanceV2 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2)）。

## 关键字段与适用条件

### `ALIYUN::CR::InstanceV2`

[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2)

- `Properties.DefaultOssBucket`（可选，布尔）：默认与自定义 OSS 存储的适用范围见「何时采用」；未明确选择存储方案时可不填写，一旦明确选择（包括选择默认存储），把选择显式写入对应属性。
- `Properties.CustomOssBucket`：自定义 OSS Bucket 名称；仅在 `DefaultOssBucket=false` 选择自定义存储时填写。
- `Properties.PaymentType`、`Properties.InstanceType`、`Properties.Period`：按费用、规格与周期要求选择；这些字段的取值、必填性与联动条件未在本页确认，使用前逐项核对[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2)，不在正文推断。

### `ALIYUN::CR::Instance`

以下仅列会改变实例创建或校验结论的字段；完整定义见[官方 Instance schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instance)。

- `Properties.InstanceName`：3 到 30 个小写字母、数字或连字符，且首尾不能是连字符；官方校验模式为 `^[a-z0-9][a-z0-9-]{1,28}[a-z0-9]$`。
- `Properties.InstanceType`：企业版规格；常见示例包括 `Basic`、`Standard`、`Advanced`，完整定义与版本差异以官方 schema 为准。
- `Properties.ImageScanner`：安全扫描引擎；常见示例包括 `ACR`、`SAS`，仅在需要安全扫描配置时写入。
- `Properties.Period`：预付费周期，单位为月；创建预付费实例时按目标 schema 确认必填性，年度付费产品需为 12 的整数倍，常见示例包括 1、2、3、6、12、24、36、48、60。
- `Properties.RenewalStatus`：`AutoRenewal` 或 `ManualRenewal`，默认 `ManualRenewal`；设为 `AutoRenewal` 时必须同时设置 `RenewPeriod`。
- `Properties.RenewPeriod`：自动续费周期，单位为月；仅在 `RenewalStatus=AutoRenewal` 时需要。
- `Properties.InstanceStorageName`：自定义 OSS Bucket 名称；仅在明确要求自定义存储时填写。
- `Properties.ResourceGroupId`：资源组 ID；仅在需要资源组归属时填写。

### `DATASOURCE::CR::Instance`

[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cr-instance)

- `Properties.InstanceId`（必填）：要查询的已有企业实例 ID。
- `Properties.RefreshOptions`（可选）：控制栈更新时是否刷新数据源；常见示例包括 `Always`、`Never`，默认值与完整定义以[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cr-instance) 为准。

## 易错边界

- 两种实例资源的自定义存储键名不同：`ALIYUN::CR::Instance` 用 `InstanceStorageName`；`ALIYUN::CR::InstanceV2` 用 `CustomOssBucket`，并以 `DefaultOssBucket=false` 显式选择自定义存储。不要跨资源照搬键名，也不要凭字段相似性推断取值。
- 默认与自定义 OSS 存储是互斥选择；`DefaultOssBucket` 的布尔值决定路径，`CustomOssBucket` 只在自定义路径填写。
- 输出 `InstanceSpecification` 与输入 `InstanceType` 名称不同，引用输出时按官方返回名使用。
- 续费联动：`RenewalStatus=AutoRenewal` 而缺失 `RenewPeriod` 会造成配置不完整；手动续费为默认状态，未要求自动续费时不主动补齐。
- 复用已有实例时不要误建 `InstanceV2`；需要查询属性时使用 `DATASOURCE::CR::Instance`。
- 引用已有实例的参数选择器用 `ALIYUN::CR::Instance::InstanceId`，不要写成 `InstanceV2` 前缀；通用参数选择器细节见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 官方来源

- `ALIYUN::CR::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instance
- `DATASOURCE::CR::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-cr-instance
- `ALIYUN::CR::InstanceV2`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2
- 容器镜像服务概述：https://help.aliyun.com/zh/acr/product-overview/what-is-container-registry
