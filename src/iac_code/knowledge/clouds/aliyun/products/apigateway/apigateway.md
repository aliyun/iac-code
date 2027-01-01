# API 网关（API Gateway）

阿里云 API 网关是 Higress 企业版，分为云原生 API 网关与 AI 网关（[产品指南](https://help.aliyun.com/zh/api-gateway/)）。部署前确认规格可售、可用区库存、账号权限与运行状态。

## 核心选型

- **产品形态**：云原生 API 网关整合 API 管理、流量和微服务网关。AI 网关代理大模型 API 与 MCP Server。专享实例与两者的对应关系需另查[区分产品形态与实例适用场景](knowledge://clouds/aliyun/products/apigateway/product-form-instance-scenarios.md)。
- **实例**：新建专享实例用 `ALIYUN::ApiGateway::Instance`，必填 `HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId`。只读查询用 `DATASOURCE::ApiGateway::Instance`，必填已有 `InstanceId`。同栈先建后查时用 `Fn::GetAtt` 取实例 ID。详见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)、[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)和[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)。
- **调用方凭据**：要创建 API 密钥时先确认要调用的服务。传统 API 网关用 `ALIYUN::ApiGateway::App` 创建应用，自带默认密钥对，无独立密钥资源。`AppKey` 和 `AppSecret` 是可选输入，可用 `Fn::GetAtt` 引用，勿明文输出。已有应用可在应用详情添加密钥对，调用受保护的 API 还需授权到目标环境。
- **后端签名**：`ALIYUN::ApiGateway::Signature` 必填 `SignatureName`、`SignatureKey`、`SignatureSecret`。名称不可更新，Key 和 Secret 可轮换。唯一输出为 `SignatureId`，详见[新建后端签名](knowledge://clouds/aliyun/products/apigateway/create-backend-signature.md)。
- **签名绑定**：用 `ALIYUN::ApiGateway::SignatureBinding` 将签名绑定到指定环境的 API。必填 `ApiIds`、`GroupId`、`SignatureId`、`StageName`，均可更新。`TEST` 绑定仅在测试环境生效，详见[绑定后端签名到 API](knowledge://clouds/aliyun/products/apigateway/bind-backend-signature-to-api.md)。
- **把插件按环境绑定到 API**：用 `ALIYUN::ApiGateway::PluginAttachment`，`ApiId`、`PluginId`、`StageName` 三项必填且不允许更新；绑定/解绑须 API 已发布，绑定只对指定环境生效。改绑前先核实 ROS 更新行为，不预设替换、拒绝或报错；「不允许更新」不等于栈更新结果已确定（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-pluginattachment)）。输入写法与参数限制、发布排查与输出归属按需见[绑定插件到 API](knowledge://clouds/aliyun/products/apigateway/bind-plugin-to-api.md)。
- **VPC 授权与实例、签名、ACL 职责不同**：让专有网络内 ECS/SLB 后端经网关对外服务用 `ALIYUN::ApiGateway::VpcAccessConfig`；建实例、建签名、只读查询实例或 ACL 都不等于已授权。`InstanceId`、`Name`、`Port`、`VpcId` 四项必填且均允许更新，`InstanceId` 填后端 ECS/SLB 实例 ID 且须属于 `VpcId` 指定专有网络，不是网关实例 ID；选用、授权报错与授权后后端仍不可达的排查见[排查 VPC 授权配置](knowledge://clouds/aliyun/products/apigateway/vpc-access-troubleshooting.md)。
- **实例变更**：顶层仅 `Tags` 允许更新（[资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）。修改其他属性前先确认栈更新行为及影响，详见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。
- **计费方式**：默认按量付费 `PostPaid`；选包年包月 `PrePaid` 时 `PricingCycle` 条件必填，`Duration` 合法范围随周期不同，创建前定妥。
- **核对输出和引用目标**。实例、数据源、签名与插件绑定资源各有自己的输出。VPC 授权与后端签名绑定资源均无 `Fn::GetAtt` 返回，引用时按 `Resources` 下实际声明的逻辑 ID 写 `Ref`，不能从类型短名推断。
- **可用区与规格是动态数据**：`ZoneId` 必须经 `DescribeZones` 查询受支持列表，规格与可用区示例不是穷尽枚举，不要臆造取值。

## 关键约束

- 属性取值以官方枚举与 schema 为准，不写口语化值或自造组合；未列出的字段不代表不存在，追加属性前查官方 schema 或 ROS `GetResourceType`，不以 API/SDK 参数推断 ROS 属性层级；官方描述不完整或有歧义的约束先核实，仍无法确认时明确说明。

## 相关 ROS 资料

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板整体结构、条件部署与常用函数。
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数写法与控制台参数元数据；具体关联取值未经官方来源覆盖时先核实。
