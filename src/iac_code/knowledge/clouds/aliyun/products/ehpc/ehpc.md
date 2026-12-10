# 弹性高性能计算（E-HPC）ROS 指南

弹性高性能计算 E-HPC（Elastic High Performance Computing）聚合云上计算能力，以并行计算处理科学、工程和商业问题，适用于科研、工程仿真、气象、基因测序和图像处理等场景。它将计算、网络、调度软件与共享存储组织为可弹性扩展的集群。[E-HPC 产品概述](https://help.aliyun.com/zh/e-hpc/e-hpc-1-0/product-overview/what-is-e-hpc/)

## 先确定操作与集群来源

创建集群、添加用户、查询节点是三种独立操作，不要机械地同时声明三类资源：

- **同栈新建集群**：声明 `ALIYUN::EHPC::Cluster`。后续用户资源或节点数据源的 `ClusterId` 使用 `{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}`，该引用建立隐式依赖，无需仅为排序另加 `DependsOn`。
- **复用已有集群**：只声明实际需要的 `ALIYUN::EHPC::Users` 或 `DATASOURCE::EHPC::Nodes`，由调用方通过 `String` 参数提供集群 ID 并用 `Ref` 引用；不要仅为添加用户或查询节点再创建集群。

这里传递的是集群 ID，不是集群名称或节点 ID。仅查询或仅添加用户时，无须声明另外两种资源。

## 创建集群：`ALIYUN::EHPC::Cluster`

该资源创建包含管控、登录和计算角色的集群，不是已有集群的查询句柄。产品仅支持 VPC；基础必填属性为 `Name`、`VSwitchId`、`EcsOrderLoginCount`、`EcsOrderLoginInstanceType`、`EcsOrderManagerInstanceType`、`EcsOrderComputeCount`、`EcsOrderComputeInstanceType`。先确定交换机和各角色实例规格，再按业务需要选择认证、镜像、调度、存储、计费和高可用等能力；部署模式产生的其他条件必填项不能用这份基础清单代替。

节点数量的来源差异、边界取值及具体配置判断见[创建与配置 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)。完整字段见 [`ALIYUN::EHPC::Cluster` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-cluster#concept-2427604)。

`Fn::GetAtt` 可获取 `ClusterId`、`Name`、`SecurityGroupId`、`EcsInfo`。向同栈用户资源或节点数据源传递 `ClusterId`；读取 `EcsInfo` 内部字段前应核对当前返回值结构。

## 添加集群用户：`ALIYUN::EHPC::Users`

该资源向目标集群批量添加用户，不创建集群或节点。`ClusterId` 与 `Users` 均必填；`Users` 是用户对象列表而非 JSON 字符串，每项必须包含 `Name`、`Password`、`Group`。`Group` 的 `users` 适用于普通提交、调试作业，`wheel` 提供 sudo 能力，应按实际权限选择。含密码的列表经 `Json` 参数传入时，应设置 `NoEcho: true`。

`ClusterId` 和列表项 `Name` 不可更新；该资源没有 `Fn::GetAtt` 输出，不要套用集群资源的输出。批量边界、字段约束与更新行为见[添加 E-HPC 集群用户](knowledge://clouds/aliyun/products/ehpc/add-users.md)及 [`ALIYUN::EHPC::Users` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ehpc-users)。

## 查询集群节点：`DATASOURCE::EHPC::Nodes`

该数据源只读查询 `ClusterId` 指定的集群，不创建、扩缩或修改节点，也不是创建集群后的必需附属资源。只有 `ClusterId` 必填；集群来源和引用方式见上文。可按 `Role`、主机名或私网 IP 缩小查询范围，过滤条件不会变更节点。

`Fn::GetAtt` 可获取 `NodeIds`（节点 ID 列表）和 `Nodes`（节点详情列表），两者不能混用。过滤、栈更新时的 `RefreshOptions` 及输出边界见[查询 E-HPC 集群节点](knowledge://clouds/aliyun/products/ehpc/query-nodes.md)及 [`DATASOURCE::EHPC::Nodes` 官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377)。

## 核对依据与验证边界

按实际资源核对目标环境的 ROS `GetResourceType`，确认必填性、`AllowedValues`、`Range`、列表项结构和输出。网页与 schema 有差异时保留适用边界，不拼合不同版本或选择较宽松限制；节选中的示例不是完整枚举，API/SDK 参数名也不能替代 ROS 属性层级。

通用 `Conditions`、`Ref`、`Fn::GetAtt` 和 `Outputs` 语法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。JSON 可解析、schema 与引用检查通过，不代表实例规格有库存、账号有权限、集群部署成功或节点运行健康。
