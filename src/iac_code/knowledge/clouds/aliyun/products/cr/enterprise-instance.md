# ACR 企业实例创建与查询

## 何时采用
- 只查询已有企业实例：使用 `DATASOURCE::CR::Instance`。`Properties.InstanceId` 必填；`Properties.RefreshOptions` 可选，取值 `Always`、`Never`，默认 `Never`。常用返回值包括 `InstanceId`、`InstanceName`、`InstanceSpecification`、`CreateTime`、`ModifiedTime`、`ResourceGroupId`。见 [DATASOURCE::CR::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-cr-instance)。
- 随栈新建付费企业实例：实例生命周期需要由 ROS 管理时，创建 `ALIYUN::CR::Instance` 或 `ALIYUN::CR::InstanceV2`。用户已明确资源类型时按该类型配置；未明确时结合付费要求、所需属性和返回值决定。
- 复用已有企业实例：实例 ID 声明为输入参数，下游命名空间、仓库、VPC 绑定用 `Ref` 引用；模板内不创建实例资源。

## `ALIYUN::CR::Instance` 配置判断
- `Properties.InstanceName`：必填。名称为 3～30 位小写字母、数字或短划线（`-`），短划线不能位于首尾；常见正则为 `^[a-z0-9][a-z0-9-]{1,28}[a-z0-9]$`。
- `Properties.InstanceType`：必填，影响企业版规格与费用。常见示例包括 `Basic`、`Standard`、`Advanced`；完整取值与地域可用性以 [ALIYUN::CR::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instance) 为准。
- `Properties.ImageScanner`：官方 schema 将其列为必填，用于选择安全扫描引擎。常见示例为 `ACR`、`SAS`；完整取值以 schema 为准。
- `Properties.Period`：预付费周期，单位月；官方 schema 将其列为必填，并说明创建预付费实例时必选。按年付费产品需为 12 的整数倍，常见示例为 `1`、`2`、`3`、`6`、`12`、`24`、`36`、`48`、`60`。
- `Properties.RenewalStatus` 与 `Properties.RenewPeriod`：常见续费状态为 `AutoRenewal`、`ManualRenewal`，官方说明默认 `ManualRenewal`；选择 `AutoRenewal` 时必须同时设置 `RenewPeriod`（单位月）。
- `Properties.InstanceStorageName`：可选，用于指定自定义 OSS Bucket 名称；`Properties.ResourceGroupId` 可选，用于指定资源组。

## `ALIYUN::CR::InstanceV2` OSS 选择
- `Properties.DefaultOssBucket` 是可选布尔属性。显式选择默认 OSS Bucket 时设为 `true`，实例使用服务默认存储空间，适合无需自管存储的场景。
- 选择自定义 OSS Bucket 时设为 `false`，并通过 `Properties.CustomOssBucket` 指定 OSS 存储空间名称，适合需要使用自有存储空间的场景。
- 用户未明确选择时不主动补齐该可选属性；明确选择默认或自定义时，把选择写入对应属性并回读确认。见 [ALIYUN::CR::InstanceV2](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancev2)。
- `InstanceName`、`InstanceType`、`PaymentType` 等其他创建字段按费用与版本要求选择；完整枚举、必填性与联动需要时以该 schema 为准。可返回 `InstanceId` 供下游资源引用。

## 依赖与引用
- 下游命名空间、仓库、VPC 绑定应引用同一个实例 ID：随栈新建实例用 `Fn::GetAtt` 读取 `InstanceId`；已有实例用 `Ref` 引用实例 ID 参数。
- `DATASOURCE::CR::Instance` 只读取实例信息，不能替代创建资源，也不会改变实例配置。

## 易错边界
- OSS 字段不能跨资源照搬：`ALIYUN::CR::Instance` 使用 `InstanceStorageName`；`ALIYUN::CR::InstanceV2` 用 `DefaultOssBucket` 与 `CustomOssBucket` 表达默认或自定义二选一。
- 实例规格、付费周期、扫描引擎会影响成本与能力；取值未列全时查询官方 schema，不凭字段名推断完整约束。
- 实例名称用于创建与展示，跨资源引用和输出实例身份时使用 `InstanceId`。
