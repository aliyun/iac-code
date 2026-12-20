# 为已有终端节点服务挂载服务资源

返回主入口：[私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

## 何时采用与排查顺序

向**已存在**的终端节点服务追加服务资源（复用已有服务、跨栈引用服务、后端独立生命周期或按可用区增量补充）时，声明 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`；官方定义为“为终端节点服务添加服务资源”（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)）。

追加失败或交付前自查时，先把问题归入下表，再按表格从上到下推进；表中入口都在本页，每步关键约束就地给出并附直达链接。先完成前一步结论再进入下一步，不要先改消费侧配置，也不要对不可更新字段原样重试。只有确认需要继续调整使用方网络细节时，再读[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。

| 决策先后 | 先回答的问题 | 就地查阅 |
|---|---|---|
| 1. 选路径 | 已有服务追加后端，还是新建服务一次性声明？同一后端是否重复挂载？ | 第一步 |
| 2. 核字段 | `ServiceId`、`ResourceId`、`ResourceType` 是否分别绑定终端节点服务、后端实例和后端类型？ | 第二步与“返回值与引用” |
| 3. 定可用区 | 后端实例真实可用区是什么？`ZoneId` 是否按后端类型填写？ | 第三步 |
| 4. 核交集 | 消费侧终端节点可用区是否与服务提供可用区有交集？ | 第四步 |
| 5. 替换重试 | 是否要修改创建后不允许更新的字段？ | 第五步 |

查阅边界：本页已核对类型名、四个属性的类型、必填性、可更新性与返回值，可直接用于模板静态自查；不要仅为复核同一结论再联网检索。本页未覆盖的字段或版本差异才查官方定义；官方链接暂时无法访问时，按本页已注明出处的结论继续，不把访问失败推断成约束缺失。

## 第一步：先定资源路径

- 已有服务需要增删或替换单个后端挂载：用本资源，后端可与服务分栈、分生命周期管理。
- 新建服务并一次性声明后端：直接写在 `ALIYUN::PrivateLink::VpcEndpointService` 的 `Resource` 对象列表中，不必引入本资源（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)）。
- 两条路径不要对同一后端重复挂载：规划时确认同一 `ServiceId` 下的同一 `ResourceId` 未同时出现在服务内 `Resource` 列表和本资源声明中。

## 第二步：核对字段语义绑定

本资源是独立 ROS 资源，属性平铺在自身 `Properties` 下，不照抄 `VpcEndpointService.Properties.Resource` 列表项的嵌套形态；字段约束以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)属性表为准：

- `Properties.ServiceId`（必填、不允许更新）：要添加服务资源的终端节点服务 ID；同栈用提供方 `Fn::GetAtt` 的 `ServiceId`，跨栈以参数承接。
- `Properties.ResourceId`（必填、不允许更新）：已有服务资源实例 ID；不是终端节点服务 ID、交换机 ID 或业务开关，参数名不能替代语义绑定。
- `Properties.ResourceType`（必填、不允许更新）：服务资源类型，须与实例实际类型对应；官方定义列出 `slb`（CLB）、`alb`（ALB）、`nlb`（NLB），目标版本新增类型仍以官方定义为准，不要改成产品缩写或大小写变体。
- 取值来源：按交付要求决定外部参数、字面量或固定取值；外部输入逐项声明参数并引用，字面量必须与实例实际类型一致。

输入属性的 ROS 类型均为 `String`，不要因服务内 `Resource` 是对象列表而把本资源属性声明为对象或列表。跨栈或外部输入用 ROS 参数承接时，逐项核对参数与目标属性的语义绑定：`ServiceId` 只承接终端节点服务 ID，`ResourceId` 只承接已有后端实例 ID，`ResourceType` 只承接后端类型；不要因参数名相似而误用另一资源、业务开关或环境开关输入。

## 第三步：从后端实例确定可用区

- 先从**后端实例自身信息**确认实例真实所属可用区，再决定 `ZoneId` 取值；不从终端节点服务既有资源列表或消费侧规划倒推。
- `Properties.ZoneId`（可选、不允许更新）：**服务资源所属的可用区**，填写时必须与后端实例实际可用区一致（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)）。
- 是否填写先按后端类型判定：中文官方属性表将其整体列为可选；ROS Schema 摘录注明服务资源为 ALB、NLB 或 GWLB 实例时必填。据此 CLB（`slb`）后端可不填，ALB（`alb`）、NLB（`nlb`）及摘录提到的 GWLB 后端填写；两处官方表述存在差异，最终以目标资源属性表核对，不把服务内 `Resource` 列表结构或只列三个必填项的示例当作本资源约束。

## 第四步：核对消费侧可用区交集

同地域接入时，终端节点可用区必须在终端节点服务提供服务的可用区（与服务资源所属可用区一致）中选择，否则无法建立连接（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）：

- 追加新可用区后端后，确认消费侧终端节点是否覆盖该可用区；发现不一致时先回到第三步确认后端实际可用区，区分是后端或 `ZoneId` 声明错误还是消费侧未覆盖，再决定是否调整消费侧，不要未查后端就归因于消费侧配置。
- `ALIYUN::PrivateLink::VpcEndpoint` 的 `Zone` 可更新，需要调整消费侧可用区时据此更新（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint#concept-2021401)）；仅当还要修改交换机、IP 或安全组等使用方网络细节时，再进入[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。

## 第五步：不可更新字段一律走替换

`ServiceId`、`ResourceId`、`ResourceType`、`ZoneId` 创建后均不允许更新（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)）。已提交声明需要纠正或更换服务、资源实例、资源类型或服务资源可用区时，按“替换挂载”重新声明，不要原地更新：

- 替换前评估已接入消费方的流量影响。
- 部署失败先按第一至四步回读模板中的路径、字段来源、可用区声明与交集，再决定替换内容；不可更新字段错误不要原样重试。
- 仍失败时结合控制台或 API 的具体报错与官方资源定义核对；不臆造错误码或云端结果，挂载状态、连接健康与实际变更结果由部署方核实。

最短局部片段（占位符仅示意嵌套，不是固定取值；`ResourceType` 按取值来源写字面量或参数引用，`ZoneId` 按第三步决策填写，不需要显式表达可用区时可省略）：

```json
"Properties": {
  "ServiceId": { "Ref": "<ServiceIdParam>" },
  "ResourceId": { "Ref": "<BackendInstanceIdParam>" },
  "ResourceType": "slb",
  "ZoneId": { "Ref": "<BackendZoneParam>" }
}
```

## 返回值与引用

`Fn::GetAtt` 可读 `ResourceId`、`ServiceId`、`ResourceType`；官方返回值未列 `ZoneId`。输出或下游引用需要后端实例 ID 时，读取 `ResourceId` 返回值，不要把挂载资源自身当作后端实例 ID 引用；需要核对可用区时回查后端实例或服务配置，不要把输入属性 `ZoneId` 当作可读取的返回值。排查输出错误时，先区分本资源创建时的输入属性与 `Fn::GetAtt` 可读返回值，不用其他资源或只读查询接口的返回字段替代本资源返回值。

## 易错边界

- 与 `VpcEndpointService.Properties.Resource` 不混用字段与路径：本资源是独立资源，`ServiceId`、`ZoneId` 等平铺在自身 `Properties` 下；后者是服务内的对象列表，每项含 `ZoneId`、`ResourceId`、`ResourceType`。新建服务一次性声明后端不要再建挂载对象重复声明，已有服务追加后端也不要把这些字段写成 `VpcEndpointService` 顶层属性。
- 官方属性表列出 `ZoneId` 且标为可选、不允许更新；不要把“本资源没有 ZoneId”一类摘要或只列三个必填项的示例当作结论，该字段按第三步决策填写并须与后端实际可用区一致。
- 枚举以本资源官方定义为准，不与服务侧 `ResourceType` 的文档取值互相套用；服务资源与消费侧交换机的可用区交集约束见第四步。
