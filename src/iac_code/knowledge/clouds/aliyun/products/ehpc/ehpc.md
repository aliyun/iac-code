# 弹性高性能计算（E-HPC）

弹性高性能计算 E-HPC（Elastic High Performance Computing）是阿里云的高性能计算服务，将计算能力积聚，以并行计算方式解决更大规模的科学、工程和商业问题，广泛用于科研机构、石油勘探、金融市场、气象预报、生物制药、基因测序、图像处理等行业（[什么是弹性高性能计算E-HPC](https://help.aliyun.com/zh/e-hpc/e-hpc-1-0/product-overview/what-is-e-hpc/)）。集群由管控、登录与计算节点组成，配套 NAS 共享存储与作业调度器。在 ROS 中，交付集群用资源 `ALIYUN::EHPC::Cluster`，查询节点用只读数据源 `DATASOURCE::EHPC::Nodes`。

## 核心选型

- 新建 HPC 集群：声明 `ALIYUN::EHPC::Cluster`，一次性交付管控、登录、计算节点及配套存储与安全组。节点构成、部署模式、调度器、镜像与软件选择见[创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)。
- 获取节点清单：声明 `DATASOURCE::EHPC::Nodes`，按角色、主机名或私网 IP 过滤节点。它只读、不创建节点；同栈查询与复用已有集群的写法见[查询集群节点](knowledge://clouds/aliyun/products/ehpc/query-cluster-nodes.md)。
- 成本与算力弹性：按量付费/包年包月、自动续费、抢占式计算节点与自动伸缩的取舍见[计费、续费与计算弹性](knowledge://clouds/aliyun/products/ehpc/billing-and-scaling.md)。
- 存储与网络配套：复用已有 NAS、安全组，还是让集群自动新建，以及登录节点访问方式，见[共享存储与网络接入](knowledge://clouds/aliyun/products/ehpc/storage-and-network.md)。

## 关键约束

以下约束会直接改变设计或配置，依据为离线官方 GetResourceType 属性摘要与[集群资源官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)：

- 集群仅支持 VPC 网络，`VSwitchId` 必填；须先有可用的 VPC 交换机。
- 登录节点数量固定为 1（`EcsOrderLoginCount` Min=Max=1）；计算节点数量 `EcsOrderComputeCount` 范围 0–99，0 为合法取值。管控、登录、计算三类节点实例规格均必填。
- 共享存储仅支持 NAS 文件存储（`VolumeType`）；`VolumeId` 留空时自动创建 Performance 型 NAS 文件系统，复用已有 NAS 需配套挂载目标。
- 集群名称 `Name` 2–64 字符，仅允许中文、字母、数字、短划线（-）、下划线（_）；登录节点 root 密码 `Password` 8–30 字符且至少包含三类字符。
- 包年包月（`EcsChargeType` 为 `PrePaid`）须配套 `Period` 与 `PeriodUnit`；`PeriodUnit` 以 schema AllowedValues `Week`/`Month`/`Year` 为准，描述文本中的 `Hour` 不可用。
- 安全组二选一：复用已有填 `SecurityGroupId`，新建填 `SecurityGroupName`。

## 实际操作判断

- 复用已有资源（NAS、安全组、SCC 实例）时填对应 ID；同栈创建时留空由集群资源自动新建。各场景的启用条件与副作用见对应专题。
- 数据源 `ClusterId` 经 `Fn::GetAtt` 指向同栈集群输出即建立隐式依赖，ROS 先创建集群再查询节点，无需 `DependsOn`；查询已有集群时由调用方经 String 参数传入集群 ID，不必声明集群资源。
- 官方描述与 schema 约束冲突时（如 `PeriodUnit` 枚举、自动续费默认值），以 schema 的 AllowedValues/默认值为准，差异详见对应专题。
- 摘要截断的枚举、首字符规则、嵌套子字段等，使用前查 ROS `GetResourceType` 或[集群资源官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)、[节点数据源官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377)确认，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。
- 通用 ROS 语法（Conditions、内建函数、Outputs 规范）见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，不属于 E-HPC 产品特有约束。
