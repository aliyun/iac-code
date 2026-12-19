# 阿里云视频监控（VS）产品入口

阿里云视频监控（Video Surveillance，VS）用于创建和管理视频监控空间（分组），在空间上集中配置设备/流接入方式、播放协议、播流与推流域名、所属服务中心、启用状态、按需拉流和状态回调。本入口覆盖原生 ROS 类型 `ALIYUN::VS::Group`（官方用途：创建业务空间），其他 VS 资源类型不在当前结论内，先核对官方 ROS 资源目录或 `ROS/GetResourceType`。字段必填性、类型、默认值、允许更新与返回值依据[官方 `ALIYUN::VS::Group` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vs-group#concept-2473472)。

## 新建空间：决策顺序与索引

标准新建（生命周期已定为新建、接入协议明确、无混合接入或目标 schema 版本差异）**只读**[新建视频监控空间的决策顺序与查阅路径](knowledge://clouds/aliyun/products/vs/group-new-space-decision.md)，可与本页同轮读取，按 ①生命周期归属 → ②接入协议与条件生效 → ③六项必填一次取齐 → ④五个可选按业务取舍 → ⑤按接入协议选输出 的固定顺序一次判定。该页已闭合字段拼写、类型、必填性、默认值、取值约束、条件生效、输入绑定与命名、参数与输出写入、`Ref`/`Fn::GetAtt` 引用写法与最小模板结构；判定完成即进入生成，不再打开其他专题，也不重复联网复核同一官方页。调用方给出逻辑 ID、命名约定、异名专用参数绑定或输出引用要求，都是标准新建的常规输入，已在该页闭合，不构成例外，也不为此预读其他专题或检索命名示例。通用技能或通用模板页的装饰类建议与调用方“仅使用指定字段”冲突时，按该页“与通用模板约定的优先级”一次判定。标准新建不浏览云厂商或产品索引，索引仅用于定位其他产品或本目录未覆盖的资源类型。

## ALIYUN::VS::Group 的用途、依赖与选型条件

- 生命周期归属先定：空间由当前栈创建并管理时声明本类型；已存在且只需引用标识时不新建同语义副本，由外部提供既有标识或先核对官方查询/导入机制（本资源没有“已有空间 ID”属性）。同栈多个空间逐个独立满足必填约束，协议、域名与地域取值不自动共享。
- 依赖边界：官方摘要未声明本资源对其他 ROS 资源的强制创建依赖。`PlayDomain`、`PushDomain` 只承载调用方提供的域名取值，`Region` 是空间所属服务中心；域名申请、备案、解析与回调服务不在本资源内，不凭字段名把配套资源加进栈。
- 条件生效决定选型：`InProtocol`（设备/流接入）与 `OutProtocol`（播放取流）分层，不能互相套用，官方只对 `OutProtocol` 声明英文逗号多值；`PushDomain` schema 必填但仅 `rtmp` 接入生效，`gb28181` 接入也不省略；`GbId`、`GbIp`、`GbPort` 仅 `gb28181` 接入适用，空间标识恒用 `Id`。
- 状态与应用名：`Enabled` 默认 `false`，只表示空间是否启用，不是资源创建开关；`App` 是唯一不可更新属性，创建前定妥。调用方明确要求保留的可选字段必须写入，即使等于服务默认值；未被要求且无业务触发的可选字段、参数层元数据与顶层可选段不主动补齐。

## 例外才展开的专题

入口与专题双向索引，按需读取，不必全读；例外触发条件与对应小节的逐项对照见决策页的“查阅路径与一次判定”。

- 复用既有空间、迁移或更新栈内空间，或出现真实绑定冲突、调用方未给命名约定：[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)。
- 混合接入源的空间划分、`InProtocol` 多值或单空间混合能力未核实、`Callback` 等能力边界未核实，或决策页 11 项清单外的字段与输出语义：[视频监控空间能力与约束](knowledge://clouds/aliyun/products/vs/group-capabilities.md)。
- 创建成功后设备接入或播放取流异常：[视频监控空间常见故障与配置排查](knowledge://clouds/aliyun/products/vs/group-troubleshooting.md)的“按条件排序的排查路径”（1→5），不先改域名或重建空间。

## 查阅边界

- 本入口与专题已记录的官方结论直接作为生成依据，同一字段问题判定一次即进入生成；仅清单外字段、目标 schema 版本差异、完整枚举或冲突项才查 `ROS/GetResourceType`，一次只走一个入口，在线渠道不可达即保持未知并按已记录结论生成，不换工具反复探路。
- 参数语法、输出条件与模板结构见[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)、[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)与[模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)；复用、迁移场景的完整核对边界见[视频监控空间创建与复用](knowledge://clouds/aliyun/products/vs/group-space-operations.md)的“资料核对边界”。
