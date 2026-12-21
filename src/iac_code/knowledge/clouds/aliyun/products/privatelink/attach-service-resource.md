# 为已有终端节点服务挂载服务资源

返回主入口：[私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

## 何时采用与场景分流

`ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 只用于**共享自建服务**的提供方侧：向**已存在**的终端节点服务追加服务资源，适合复用已有服务、跨栈引用服务、后端独立生命周期或按可用区增量补充。官方定义为“为终端节点服务添加服务资源”（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)）。

先按官方场景区分目标（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)），再在共享自建服务内按**变更对象**分流，不要按使用方账号数量复制提供方资源：

- **访问阿里云服务**：目标是已集成私网连接的阿里云服务时，阿里云作为服务提供方，使用方在自己的 VPC 中创建 `ALIYUN::PrivateLink::VpcEndpoint` 并指定阿里云服务名称（`ServiceName`），请求经 PrivateLink 转发至相应阿里云服务；不需要自己发布终端节点服务，也不需要本资源或负载均衡后端挂载。具体可接入云服务、服务名称与授权要求以官方[集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)清单核对，不在本页推断清单内容或跨地域能力；使用方终端节点形态、访问控制与网络配置见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。
- **共享自建服务**：自己是提供方、要把负载均衡背后的服务共享给其他 VPC 或账号时，才创建终端节点服务并选择 NLB、CLB 或 ALB 作为服务资源；使用方仍要在自己的 VPC 中创建 `ALIYUN::PrivateLink::VpcEndpoint`，指定提供方服务名称或服务 ID 建立连接，两侧资源缺一不可（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)）。已有服务需要增删或替换单个后端挂载时用本资源，后端可与服务分栈、分生命周期管理；新建服务并一次性声明后端时写在 `ALIYUN::PrivateLink::VpcEndpointService` 的 `Resource` 对象列表中（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)）。规划时确认同一 `ServiceId` 下的同一 `ResourceId` 未同时出现在服务内 `Resource` 列表和本资源声明中，避免重复挂载。

**新增使用方与新增服务资源的判定**：官方共享自建服务链路是提供方配置服务白名单授权其他账号，使用方在自己的 VPC 中创建接口终端节点，请求经 PrivateLink 转发到该服务（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)）。据此先区分接入身份与后端拓扑：

- **只新增使用方**（常见为新增跨账号账号或 VPC）：终端节点服务、负载均衡后端与可用区都不变，只是新的使用方要访问同一已发布服务时，**不新增提供方挂载**，也不为每个使用方复制一个终端节点服务。提供方把使用方账号加入 `ALIYUN::PrivateLink::VpcEndpointService` 的白名单（`Properties.User`，服务由 ROS 栈声明时更新该列表，[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)），连接经自动或人工审批接受；使用方在自己的 VPC 中创建 `ALIYUN::PrivateLink::VpcEndpoint` 接口终端节点，`ServiceId` 或 `ServiceName` 指向**同一个**服务，可用区仍须与既有服务资源可用区有交集（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。授权与审批细节见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，接入细节见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。
- **确需新增服务资源**：出现新的或需要替换的后端实例、后端类型或可用区，要把新的服务资源加入同一终端节点服务时，才按本页声明 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`；不要为“新增使用方”追加第二份相同 `ResourceId` 挂载。
- **判定顺序与报错处置**：先问“变更的是接入身份还是后端拓扑”，再核对既有服务的资源列表、白名单与可用区；重复挂载或不可更新字段报错时，先修正声明或授权，不要原样重试，也不要用另建服务绕过。

新建服务并同栈声明后端时见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)；涉及使用方终端节点形态、交换机、IP 或安全组时再读[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。

## 字段语义与绑定

本资源是独立 ROS 资源，属性平铺在自身 `Properties` 下，不照抄 `VpcEndpointService.Properties.Resource` 列表项的嵌套形态。官方属性表共四个属性，ROS 类型都是 `String`，必填项、更新标记与取值见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)：

- `Properties.ServiceId`（必填、不允许更新）：要添加服务资源的提供方终端节点服务 ID。同栈用提供方 `Fn::GetAtt` 的 `ServiceId`，跨栈以参数承接。它与 `VpcEndpoint.ServiceId` 的官方英文描述相近，但后者是使用方终端节点的接入目标；不要因描述或参数名相似而把消费侧目标误绑到提供方挂载。
- `Properties.ResourceId`（必填、不允许更新）：已有服务资源实例 ID，不是终端节点服务 ID、交换机 ID 或业务开关。需要后端实例 ID 时绑定该实例，而不是服务或挂载对象。
- `Properties.ResourceType`（必填、不允许更新）：服务资源类型，须与实例实际类型对应。官方定义列出 `slb`（CLB）、`alb`（ALB）、`nlb`（NLB）；目标版本新增类型以官方定义为准，不要改成产品缩写或大小写变体。它是后端类型输入，不是环境或业务开关；需要把取值限定为官方枚举子集时，在承接该输入的参数上用 `AllowedValues` 表达限制，资源属性仍 `Ref` 该参数，不要把限定取值写成属性字面量而省掉对应的外部输入参数。
- `Properties.ZoneId`（可选、不允许更新）：服务资源所属可用区，填写时必须与后端实例实际可用区一致。

不要因参数名相似而误用另一资源的输入；`ServiceId`、`ResourceId`、`ResourceType` 分别对应服务、后端实例和后端类型，逐项核对语义绑定。三者是不同对象的输入，外部输入逐项独立承接：不要把同一个参数同时绑到 `ServiceId` 与 `ResourceId`，也不要用消费侧接入目标或后端类型参数替代后端实例 ID。

把这三个必填输入作为外部参数承接时，ROS 参数的“必填”由**不设置 `Default`** 表达：未设默认值的参数在创建资源栈时必须赋值，否则报错。参数定义中的 `Required` 仅在前端体现效果、不参与后端校验，不是让输入必填的机制，无需为表达必填而额外写入（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。

## 可用区与消费侧交集

**声明规则**：`slb`（CLB）后端可省略 `ZoneId`；`alb`（ALB）、`nlb`（NLB）及 Schema 摘录提到的 GWLB 后端必须填写；填写值取自**后端实例自身信息**中的真实所属可用区，不从终端节点服务既有资源列表或消费侧规划倒推。依据：中文官方属性表将 `ZoneId` 整体列为可选，ROS Schema 摘录注明服务资源为 ALB、NLB 或 GWLB 实例时必填；两处表述的差异按此保守规则处理。已列后端类型按本页规则声明；后端类型超出上述范围或目标版本变化时再查官方资源属性表。不把服务内 `Resource` 列表结构或只列三个必填项的示例当作本资源约束，也不据摘录推断完整枚举。

追加新可用区后端后，按主入口的可用区交集约束（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）确认消费侧终端节点是否覆盖该可用区；发现不一致时先确认后端实际可用区与 `ZoneId` 声明，再决定是否调整消费侧。`ALIYUN::PrivateLink::VpcEndpoint` 的 `Zone` 可更新，需要调整消费侧可用区时据此更新（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint#concept-2021401)）；交换机、IP 或安全组等使用方网络细节见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。

## 更新、替换与返回值

`ServiceId`、`ResourceId`、`ResourceType`、`ZoneId` 创建后均不允许更新（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)）。需要纠正或更换服务、资源实例、资源类型或服务资源可用区时，按替换挂载重新声明，不要原地更新；替换前评估已接入消费方的流量影响。不可更新字段报错时，先修正声明再替换，不要原样重试。挂载状态、连接健康与实际变更结果由部署方结合控制台或 API 核实，不臆造错误码或云端结果。

最短局部片段（占位符仅示意嵌套，不是固定取值；`ResourceType` 按取值来源决定参数引用或字面量，`ZoneId` 按后端类型决策填写或省略）：

```json
"Properties": {
  "ServiceId": { "Ref": "<ServiceIdParam>" },
  "ResourceId": { "Ref": "<BackendInstanceIdParam>" },
  "ResourceType": { "Ref": "<ResourceTypeParam>" },
  "ZoneId": { "Ref": "<BackendZoneParam>" }
}
```

官方 `Fn::GetAtt` 返回值共 `ResourceId`、`ServiceId`、`ResourceType` 三项，未列 `ZoneId`。`ResourceId` 是服务资源 ID（即后端实例 ID），`ServiceId` 是终端节点服务 ID，`ResourceType` 是服务资源类型。输出或下游引用需要后端实例 ID 时读取 `ResourceId` 返回值，不要把挂载资源自身当作后端实例 ID 引用；需要核对可用区时回查后端实例或服务配置，不要把输入属性 `ZoneId` 当作可读取返回值。排查输出错误时，先区分本资源创建输入与 `Fn::GetAtt` 可读返回值，不用其他资源或只读查询接口的返回字段替代本资源返回值。

## 易错边界

- 把访问阿里云服务误当共享自建服务：接入已集成私网连接的阿里云服务时，不要为接入而新建 `VpcEndpointService`、声明本资源或挂载负载均衡后端；使用方终端节点指定阿里云服务名称即可。
- 把新增使用方误当新增服务资源：同一已发布服务只新增跨账号使用方且后端、可用区不变时，先维护白名单与连接审批，再由使用方创建终端节点；不重复挂载同一后端，也不为该使用方另建服务。
- 与 `VpcEndpointService.Properties.Resource` 不混用字段与路径：本资源属性平铺在自身 `Properties` 下；后者是服务内对象列表。已有服务追加后端时不要把本资源字段写成 `VpcEndpointService` 顶层属性，新建服务一次性声明后端时不要再建挂载对象重复声明。
- 官方属性表列出 `ZoneId` 且标为可选、不允许更新；不要把“本资源没有 `ZoneId`”一类摘要或只列三个必填项的示例当作结论。
- 枚举以本资源官方定义为准，不与服务侧 `ResourceType` 的文档取值互相套用；服务资源与消费侧可用区交集按上文核对。
