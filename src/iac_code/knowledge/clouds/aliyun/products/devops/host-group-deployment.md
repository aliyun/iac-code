# 配置主机组与部署目标

返回[云效 DevOps 资源编排](knowledge://clouds/aliyun/products/devops/devops.md)。本专题说明 `ALIYUN::DEVOPS::HostGroup` 的目标选择与变更影响；创建前提、必填输入和输出见主入口及 [HostGroup 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup)。

## 何时采用哪种目标选择

- 已确定部署机器清单时，使用 `MachineInfos` 明确列出机器。每个列表项必须有 string 类型的 `MachineSn`；`AliyunRegionId`、`InstanceName`、`Ip` 是可省略的 string 字段。机器标识不能从 ECS API 或 SDK 的相似字段推测。
- 目标由 ECS 标签维护时，可使用 `EcsLabelKey` 与 `EcsLabelValue` 表示标签键值条件；已有标签 ID 时使用 `TagIds`，长度约束为 0–10 项。这些字段描述的是目标选择依据，不应据此宣称离线校验已确认实际匹配到机器。
- 需要关联云效环境时使用 `EnvId`。资源级地域字段是 `AliyunRegion`，不要与 `MachineInfos` 列表项中的 `AliyunRegionId` 混用。
- 当前官方资源页记载 `Type` 支持 `ECS`。现有资料未完整证明多种目标选择方式组合时的优先级或互斥关系，需要组合使用时应查询当前官方定义，不自行补充规则。

## 依赖什么

`ServiceConnectionId` 指向已有服务连接，`HostGroup` 不能替代服务连接或 ECS 主机的准备。若还需要创建服务连接，应先核实是否存在相应 ROS 资源和官方配置方法，不能根据 `ServiceConnectionId` 名称臆造资源类型。

主机组与流水线协同时应使用目标云效企业，并在流水线定义或云效侧建立实际关联。主机组本身没有用于声明流水线关联的 `PipelineId` 输入；同栈 ID 引用和创建顺序见[配置云效流水线](knowledge://clouds/aliyun/products/devops/pipeline-configuration.md)。

## 变更与易错边界

官方资源定义只允许更新 `Name`。需要改变企业、服务连接或目标选择字段时，应按资源重建或替换的影响评估流水线关联，不能假定原主机组可以原地修改。

`MachineInfos`、`TagIds` 都是 `Properties` 下的列表，不是独立资源。`MachineInfos` 项中的 `MachineSn` 必填，其余已核实字段均为字符串；这些嵌套字段不能改写到资源顶层。

离线 schema 摘要中出现过 `EcsType=ECS_ALIYUN` 的常见示例，但现有资料未提供当前完整取值定义。需要设置 `EcsType` 时，应查询 [HostGroup 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup)或实时资源 schema，不能把该示例当成永久枚举或离线校验白名单。

字段类型和数量检查只能证明模板满足已核实的结构约束，不能证明服务连接权限、机器库存、标签匹配或部署可用性。
