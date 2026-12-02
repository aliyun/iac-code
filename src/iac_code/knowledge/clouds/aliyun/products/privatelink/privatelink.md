# 私网连接 PrivateLink

本页是阿里云私网连接 PrivateLink 的 ROS 模板生成产品参考，适用于 `ROSTemplateFormatVersion: 2015-09-01` 下 `ALIYUN::PrivateLink::VpcEndpointService`（服务提供方）与 `ALIYUN::PrivateLink::VpcEndpoint`（服务使用方）的声明与离线校验，页面路径为 `knowledge://clouds/aliyun/products/privatelink/privatelink.md`。读者可按自己拥有的服务端或消费端资产独立组合模板。字段、类型、枚举、取值与嵌套层级以目标版本官方 Schema 为准；本页未覆盖的字段或版本差异，使用前查询目标官方 Schema 确认，无法确认时明确说明。本页只覆盖模板生成与离线校验；账号权限、地域支持、可用库存、IP 余量与实际连通性须由部署方另行核对，本页不宣称这些已验证。

## 导航

页内章节：

- [角色与责任边界](#角色与责任边界)
- [已有对象与新建对象](#已有对象与新建对象)
- [资源关系与接入方式](#资源关系与接入方式)
- [提供方终端节点服务 VpcEndpointService](#提供方终端节点服务-vpcendpointservice)
- [使用方终端节点 VpcEndpoint](#使用方终端节点-vpcendpoint)
- [引用与命名规则](#引用与命名规则)
- [生成约束与易错点](#生成约束与易错点)
- [交付前检查](#交付前检查)
- [官方来源](#官方来源)

共享 Wiki（按需读取）：

- [产品知识导航](knowledge://clouds/aliyun/products/index.md)。
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：资源引用、常用函数、Outputs 与条件部署。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label` 与参数分组。

Schema 查询与校验失败处理：

- 资源属性或 Schema 不确定时：允许联网的场景用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 查目标官方 Schema；仅限离线的场景改用随附官方知识，未确认字段明确说明，不调用网络接口。
- 校验失败：定位错误 → 必要时查目标官方 Schema → 修复 → 有界重试；不要把某场景的选择当成产品全局限制。

## 角色与责任边界

- 服务提供方：在一个或多个可用区发布终端节点服务（`ALIYUN::PrivateLink::VpcEndpointService`），挂载支持 PrivateLink 的服务资源（如 VPC 内 CLB）；账号授权（`User`）与连接审批（`AutoAcceptEnabled`）属于提供方责任。
- 服务使用方：在自己的 VPC 中创建终端节点（`ALIYUN::PrivateLink::VpcEndpoint`），系统在所选交换机中生成 ENI；消费侧安全组控制 ENI 流量，VSwitch 提供私网地址。
- 服务资源所在可用区与消费侧交换机（VSwitch）所在可用区必须有交集，否则无法建立连接。
- 账号、地域、可用区需分别核对；跨账号归属、授权状态与连接健康不能只从模板推断。

## 已有对象与新建对象

- 部署方已有的外部资源（VPC、VSwitch、安全组、服务资源实例、跨账号的服务名称/服务 ID、账号 ID 等）用 `Parameters` 传入或引用已声明资源，不在本栈重复新建，也不硬编码实例 ID。
- 只有用户要求新建的对象才写入 `Resources`。
- 引用部署方已有的支持 PrivateLink 的 VPC 内 CLB 等服务资源，可避免建立额外网络。

## 资源关系与接入方式

接入链路：消费方 VPC → 终端节点（ENI 落在消费侧 VSwitch，流量受安全组控制）→ 服务连接（受提供方账号授权与连接审批约束）→ 终端节点服务 → 服务资源（如指定可用区内的 CLB）。

- `VpcEndpointService.Properties.Resource[]` 绑定提供方服务资源，可在多个可用区发布，每项含 `ZoneId`、`ResourceId`、`ResourceType`。
- `VpcEndpoint` 通过 `Properties.ServiceId` 或 `Properties.ServiceName` 二选一接入，不同时填写；按名称接入时使用提供方发布的服务名称，不填服务 ID。
- 同栈发布并接入：使用方通过 `Fn::GetAtt` 读取提供方返回值（`ServiceId` 或 `ServiceName`）建立引用。
- 跨栈/跨账号接入：使用方以参数收到服务名称或服务 ID；提供方须先授权使用方账号（`User`），并按 `AutoAcceptEnabled` 决定自动或人工审批连接。
- `VpcEndpoint.Properties.Zone[]` 每项含 `ZoneId`、`VSwitchId`、可选 `Ip`；交换机须属于 `VpcId` 指定的 VPC 且位于该可用区。
- `VpcEndpoint.Properties.SecurityGroupId` 列表中的安全组控制终端节点 ENI 流量。

## 提供方终端节点服务 VpcEndpointService

资源类型：`ALIYUN::PrivateLink::VpcEndpointService`。属性路径相对该资源：

| 属性路径 | 类型/取值 | 说明 |
| --- | --- | --- |
| `Properties.Resource` | 对象列表 | 服务资源列表，可在多个可用区发布；每项需 `ZoneId`、`ResourceId`、`ResourceType`。 |
| `Properties.Resource[].ZoneId` | 字符串 | 服务资源所在可用区。 |
| `Properties.Resource[].ResourceId` | 字符串 | 已有服务资源实例 ID；CLB 场景为已支持 PrivateLink 的 CLB 实例。 |
| `Properties.Resource[].ResourceType` | 字符串 | 服务资源类型；官方 CLB 示例使用小写 `slb`。 |
| `Properties.User` | 账号 ID 列表 | 允许使用该服务的账号白名单；仅写入用户要求授权的账号。 |
| `Properties.AutoAcceptEnabled` | 类型以官方 Schema 为准 | 管理连接审批：启用时自动接受连接请求，关闭时连接需人工审批。 |
| `Properties.ConnectBandwidth` | 100–1024，单位 Mbit/s | 连接带宽；类型以官方 Schema 为准。 |
| `Properties.Payer` | 枚举：`Endpoint` 或 `EndpointService` | 付费方：`Endpoint` 由服务消费者承担，`EndpointService` 由提供方承担；按需求选择。 |
| `Properties.ZoneAffinityEnabled` | 布尔 | 来源仅确认类型；语义与启用条件以官方文档为准。 |
| `Properties.DeletionForce` | 布尔 | 来源仅确认类型；语义与启用条件以官方文档为准。 |

- `Fn::GetAtt` 可读：`ServiceId`、`ServiceName`、`ServiceDomain`；官方 Schema 快照另含 `MaxBandwidth`、`MinBandwidth`、`ServiceDescription`。`Ref` 返回字符串类型标识；需要服务名称或 ID 的具体值时用 `Fn::GetAtt`。
- 相关资源类型：`ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 属 PrivateLink 家族（官方 Schema 快照确认存在）；本页聚焦上述两类资源，其字段以目标官方 Schema 为准。

服务资源绑定最短局部示例（占位符仅示意嵌套，不是固定取值）：

```yaml
Properties:
  Resource:
    - ZoneId: <服务资源可用区参数或引用>
      ResourceId: <已有服务资源实例参数或引用>
      ResourceType: slb
```

## 使用方终端节点 VpcEndpoint

资源类型：`ALIYUN::PrivateLink::VpcEndpoint`。属性路径相对该资源：

| 属性路径 | 类型/取值 | 说明 |
| --- | --- | --- |
| `Properties.VpcId` | 字符串 | 使用方已有 VPC。 |
| `Properties.ServiceId` / `Properties.ServiceName` | 字符串，二选一 | 按接入契约选择其一；同栈先用提供侧返回值建立引用。 |
| `Properties.EndpointType` | `Interface` | 接口型终端节点按此资源文档取 `Interface`；其他取值以官方 Schema 为准。 |
| `Properties.EndpointName` | 字符串 | 终端节点名称。 |
| `Properties.SecurityGroupId` | 字符串列表 | 控制 ENI 流量的安全组 ID 列表。 |
| `Properties.Zone` | 对象列表 | 消费侧可用区与交换机配置。 |
| `Properties.Zone[].ZoneId` | 字符串 | 可用区；须与服务资源可用区有交集。 |
| `Properties.Zone[].VSwitchId` | 字符串 | 该可用区内、属于 `VpcId` 指定 VPC 的交换机。 |
| `Properties.Zone[].Ip` | 字符串，可选 | 如指定，必须是该交换机可用的私网地址；不填则由系统在该交换机内自动分配。 |
| `Properties.ZonePrivateIpAddressCount` | 本版本取 1 | 每可用区私网 IP 数量；类型与版本差异以官方 Schema 为准。 |
| `Properties.Tags` | 对象列表 | 业务标签，每项含 `Key`、`Value`；勿将凭据写入模板。 |

- `Fn::GetAtt` 可读：`EndpointId`、`EndpointDomain`、`ZoneDomains`（消费侧生成，客户端输出据此构造）；官方 Schema 快照另含 `EndpointName`、`ServiceId`、`ServiceName`、`VpcId`、`Bandwidth`。`Ref` 返回字符串类型标识。
- 属性集合可能随版本变化；所需属性未确认时查目标官方 Schema，不臆造。

`Zone` 嵌套最短局部示例（占位符）：

```json
"Zone": [
  {
    "ZoneId": { "Ref": "<ZoneParam>" },
    "VSwitchId": { "Ref": "<VSwitchParam>" }
  }
]
```

同栈按服务 ID 接入：`"ServiceId": { "Fn::GetAtt": ["<EndpointServiceLogicalId>", "ServiceId"] }`。

## 引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名与输出名同样逐字保留。禁止固化测试题 ID 不代表可以忽略当前用户的命名要求。
- `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
- `Fn::GetAtt`：只能获取已声明资源的合法属性；不能把参数或伪参数作为被取属性的资源。
- 两个运算符的合法目标集合不同，不得合并为同一组规则；正文各处引用规则须一致。

## 生成约束与易错点

- 最小属性填充：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可以介绍常用可选能力，但须说明启用条件，仅在用户要求时写入。
- 嵌套字段写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名、记忆或 API/SDK 参数推断 ROS 层级、拼写或枚举值。`SecurityGroupId`、`Zone` 是列表，`Zone` 项是对象，不得展平为字符串或写错嵌套层级。
- 命名空间与字段形态：PrivateLink 的 ROS 资源是 `ALIYUN::PrivateLink::VpcEndpointService` 与 `ALIYUN::PrivateLink::VpcEndpoint`，不要与 VPC 命名空间资源或 OpenAPI（如 `CreateVpcEndpointService`）的参数形态混淆；服务资源通过 `Properties.Resource` 对象列表绑定，授权账号是 `Properties.User` 列表，不要凭 API/SDK 参数或记忆另造顶层后端绑定字段。若任务或既有模板呈现其他字段形态，先查询目标资源类型的官方 Schema 确认，不得跨资源类型混用字段。
- 字段拼写（含单复数与大小写，如白名单属性为 `User`）与枚举以官方 ROS Schema 为准，不与 OpenAPI 参数取值混用。
- `ServiceId` 与 `ServiceName` 二选一；`Resource[].ResourceType` 按官方示例取小写（如 CLB 用 `slb`）；`ConnectBandwidth` 超出 100–1024（Mbit/s）无效；`Payer` 枚举为 `Endpoint`、`EndpointService`。
- 服务资源可用区与消费侧交换机可用区必须有交集；填写 `Ip` 时必须是该交换机可用的私网地址。
- 控制台展示（可选）：`AssociationProperty`、`AssociationPropertyMetadata`、多语言 `Label`、`ALIYUN::ROS::Interface` 参数分组属可选控制台能力，仅在用户要求时按模板参数规范页设置。常用选择器：VPC 用 `ALIYUN::ECS::VPC::VPCId`、可用区用 `ALIYUN::ECS::ZoneId`、交换机用 `ALIYUN::VPC::VSwitch::VSwitchId`、安全组用 `ALIYUN::ECS::SecurityGroup::SecurityGroupId`、CLB 实例用 `ALIYUN::SLB::LoadBalancer::LoadBalancerId`、账号 ID 等普通字符串输入用 `String`；其他取值按该页或官方文档确认。
- 场景选择（如按名称接入、单可用区单 ENI、单账号授权）不是产品全局限制，不得推广为通用约束；本页不固化任何具体场景的参数值、逻辑 ID 或完整模板答案。
- 改动范围：产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源；用户指定的命名及未授权改动部分必须保留。
- 任务必需但未确认的字段应查询目标官方 Schema；无法确认时在交付中说明。
- 不将凭据、密钥写入模板。

## 交付前检查

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`；至少完成语法与 ROS 结构校验；资源类型与属性名与官方 Schema 一致。
- 仅创建用户要求的资源；用户指定的逻辑 ID、参数名、输出名逐字保留；已有外部资源用参数承接。
- 必填与条件必填字段齐全；未主动添加可选默认值。
- `SecurityGroupId`、`Zone`、`Resource`、`User`、`Tags` 按列表/对象列表结构书写；`Zone` 列表项含 `ZoneId` 与 `VSwitchId`，`Ip` 可选且合法；`Resource` 列表项含 `ZoneId`、`ResourceId`、`ResourceType`。
- 枚举与范围合法（`EndpointType`、`Payer`、`ConnectBandwidth` 100–1024）；`ServiceId` 与 `ServiceName` 恰好填写其一。
- `Ref` / `Fn::GetAtt` 目标存在且合法；`Fn::GetAtt` 属性名来自目标资源的官方返回值；正文各处引用规则一致。
- 服务资源可用区与使用方交换机可用区存在交集；交换机归属等部署约束在模板内做静态一致性核对；授权账号列表、审批方式、带宽与付费方选择符合用户要求。
- 模板不含凭据；安全组规则、交换机 IP 余量、地域支持、可用库存、账号权限与实际连通性由部署方另行验证，本页不宣称已验证。
- 文档检索或网络不可用时，依据本页与共享 Wiki 生成；未覆盖字段明确标注未确认，并说明后续查询官方 Schema 的时机，不得凭记忆编造字段。

## 官方来源

- ROS 官方：`ALIYUN::PrivateLink::VpcEndpointService` — https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice
- ROS 官方：`ALIYUN::PrivateLink::VpcEndpoint` — https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpoint
- 官方模板示例（CLB 接入） — https://github.com/aliyun/ros-templates/blob/master/resources/privatelink/vpc-endpoint.yml
- 返回值属性集合依据 ROS 官方资源 Schema 快照；运行时属性集合可能与快照存在差异，版本差异以目标官方 Schema 为准。

来源 URL 用于记录出处；离线环境不访问网络抓取。