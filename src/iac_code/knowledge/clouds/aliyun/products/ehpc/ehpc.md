# 弹性高性能计算 E-HPC

阿里云弹性高性能计算 E-HPC（Elastic High Performance Computing）把云上计算能力汇聚成可并行调度的集群，用于解决更大规模的科学、工程与商业问题，常见于科研机构、石油勘探、金融市场、气象预报、生物制药、基因测序、图像处理等场景；产品定位见[官方产品概述](https://help.aliyun.com/zh/e-hpc/e-hpc-1-0/product-overview/what-is-e-hpc/)。只需单台云服务器时选择 ECS 相关资源，需要并行计算集群时才使用 E-HPC。

用 ROS 管理 E-HPC 时，先判断本栈要“创建集群”“为集群补充用户”还是“只查询节点”，再决定声明哪些资源；集群已存在时不要为了查询或账号配置而重复创建集群。通用 ROS 语法（Conditions、内建函数、Outputs 规范）见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 核心选型

| 业务操作 | ROS 类型 | 用途与选择条件 | 专题 |
| --- | --- | --- | --- |
| 新建集群 | `ALIYUN::EHPC::Cluster` | 由本栈创建并托管 E-HPC 集群（管控、登录、计算节点及调度器、域账号、应用软件和共享存储）。产品仅支持 VPC 网络，`VSwitchId` 必填；登录节点数量固定为 1；`Fn::GetAtt` 可取 `ClusterId`、`Name`、`SecurityGroupId`、`EcsInfo`。 | [创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md) |
| 补充集群用户 | `ALIYUN::EHPC::Users` | 向已有或同栈刚创建的集群批量添加用户，不创建集群或节点。`ClusterId` 与 `Users` 必填；官方文档标明 `Fn::GetAtt` 返回值为“无”。 | [管理 E-HPC 集群用户](knowledge://clouds/aliyun/products/ehpc/manage-users.md) |
| 查询节点 | `DATASOURCE::EHPC::Nodes` | 只读查询指定集群的节点 ID 或节点详情，可按节点角色、主机名或私网 IP 过滤，`Fn::GetAtt` 可取 `NodeIds`、`Nodes`；不创建或修改节点，也不能替代扩缩容。 | [查询 E-HPC 集群节点](knowledge://clouds/aliyun/products/ehpc/query-nodes.md) |

## 同栈创建与复用已有集群

- 同栈创建后继续加用户或查节点：在 `ALIYUN::EHPC::Users` 或 `DATASOURCE::EHPC::Nodes` 的 `Properties.ClusterId` 中写 `{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}`。该表达式引用集群资源输出并建立隐式依赖，ROS 先创建集群再执行后续操作，无需额外 `DependsOn`。
- 复用已有集群：只声明用户资源或节点数据源，`ClusterId` 写 `{"Ref": "<集群ID参数>"}`，由调用方提供真实集群 ID，不要为传递 ID 而创建集群资源。
- 集群创建依赖 VPC 交换机：`VSwitchId` 可引用已有交换机 ID 或同栈交换机资源输出；`VpcId`、`ZoneId` 为可选定位信息。共享存储、安全组等“复用已有”与“由集群创建”的选择见[创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)。
- 职责边界：创建集群、添加用户、查询节点分别由上述三类资源承担；节点规模与弹性由 `ALIYUN::EHPC::Cluster` 的节点数量和伸缩属性决定，不要用用户资源或节点数据源替代。

## 关键约束速查

- `ALIYUN::EHPC::Cluster`：`Name`、`VSwitchId`、`EcsOrderLoginCount`、`EcsOrderLoginInstanceType`、`EcsOrderManagerInstanceType`、`EcsOrderComputeCount`、`EcsOrderComputeInstanceType` 7 项必填属性不可省略；`EcsOrderLoginCount` 固定为 1，`EcsOrderComputeCount` 为 0–99；`Name` 为 2–64 字符并受 `ehpc.name` 约束（首字符规则以官方 schema 为准）；包年包月需配套 `Period`/`PeriodUnit`，自动续费应显式设置。
- `ALIYUN::EHPC::Users`：`Users` 为列表，每个列表项必含 `Name`、`Password`、`Group`；`ClusterId` 与列表项 `Name` 不允许更新。数量上限与列表项约束见[管理 E-HPC 集群用户](knowledge://clouds/aliyun/products/ehpc/manage-users.md)。
- `DATASOURCE::EHPC::Nodes`：只读，`ClusterId` 必须指向真实存在的集群；`Nodes` 的内部结构未在离线摘要中给出，引用子字段前先查官方定义。
- 敏感值：包含密码的参数应在 `Parameters` 下对应参数的定义内设置 `NoEcho: true`；`NoEcho` 是参数属性，不是资源属性。
- 官方描述与 schema 约束冲突时（如 `PeriodUnit` 描述文字提到 `Hour` 而枚举为 `Week`/`Month`/`Year`、`PrePaid` 自动续费描述与 `AutoRenew` 默认 `false` 不一致），以 schema 的 `AllowedValues`、长度与范围约束作为校验依据并注明差异，详见[创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)。

## 官方资料

- [E-HPC 产品概述](https://help.aliyun.com/zh/e-hpc/e-hpc-1-0/product-overview/what-is-e-hpc/)
- [`ALIYUN::EHPC::Cluster` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)
- [`ALIYUN::EHPC::Users` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-users)
- [`DATASOURCE::EHPC::Nodes` 数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377)
