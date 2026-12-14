# 用户指定通用集群类型时（ALIYUN::CS::AnyCluster）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。

`ALIYUN::CS::AnyCluster` 是 ACK 的通用集群资源类型，仅在用户明确要求使用它创建集群时选用；未指定通用类型时，托管版、ASK 等形态仍优先使用专用类型。集群形态与部署模式由 `ClusterConfig` 的内容决定，支持的部署模式与适用环境条件以该类型官方 schema 为准，不预设未核实的部署能力。

## 配置集中在 ClusterConfig，不在顶层铺开

- `ClusterConfig`（Map）是离线官方资料核实到的本类型必填属性。网络属性（VPC、交换机、容器网段等）与其他部署模式字段位于其内部，而不是资源 `Properties` 的顶层同级属性。
- 不得凭其他 CS 类型的顶层属性（如 `VpcId`、`VSwitchIds`、`Addons`、`ContainerCidr`）或 CreateCluster 等 API/SDK 参数推断 `ClusterConfig` 的内部结构，也不得把托管/ASK 集群的顶层网络属性写成本类型的顶层属性。
- 内部键名、类型、枚举、嵌套层级与各集群形态的条件必填项未在离线资料中逐项列出，使用前查本类型官方文档或 `ROS/GetResourceType` 元数据；无法确认时在交付说明中说明缺口，不预设未核实的参数值或部署结论。
- 用户要求整体以参数引用 `ClusterConfig` 时，`Properties` 只写这一个属性，不展开内部字段、不替调用方补值。配置中如含密码、kubeconfig 等敏感内容，经参数引用传入，不硬编码明文；`NoEcho` 等参数元数据按用户明确要求写入，不主动追加。
- 其他部署模式的条件必选项依据对应资源定义核对；只补用户明确要求、官方必填或条件必填的属性，可选属性仅在用户要求或条件满足时写入。

## 返回与引用边界

- 返回属性（`Fn::GetAtt`，大小写与拼写敏感，官方列表共 11 项）：`APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。集群标识用 `ClusterId`，`TaskId` 为集群创建任务 ID。
- 内网凭证属性官方拼写为 `PrivateUserKubConfig`（无 e），不要自行"更正"；kubeconfig 类返回值属敏感凭证，仅在明确要求时输出并控制共享范围，也可改用 [集群访问凭证数据源](knowledge://clouds/aliyun/products/cs/cluster-access.md)。
- `Fn::GetAtt` 的第一个元素必须是本模板已声明、类型为本资源的逻辑 ID，第二个元素须在上述官方返回列表内且大小写一致；参数与伪参数不能作为被取属性对象。不得与 `ASKCluster`、`ManagedKubernetesCluster`、`ClusterNodePool` 的属性集或返回列表混用。
- 条件化创建时，条件成立而创建集群则 `ClusterConfig` 仍为必填、内部字段仍按目标形态 schema 核对；条件不成立时资源不创建。实际属性值在资源栈执行时才产生，模板生成与离线校验不代表集群已创建。

## 官方资料

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842
