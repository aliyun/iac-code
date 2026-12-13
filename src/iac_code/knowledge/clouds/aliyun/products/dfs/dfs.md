# 文件存储HDFS（DFS）

文件存储HDFS（DFS）提供兼容 Hadoop HDFS 协议的共享分布式文件系统，适合大数据分析、计算等需要共享文件存储的负载。官方产品概述同时说明：该服务已停止新客户开通，新客户如有 HDFS 文件系统需求，建议先评估 OSS-HDFS。本入口覆盖 `ALIYUN::DFS::FileSystem` 与 `ALIYUN::DFS::AccessRule` 的产品选型、资源关系和配置边界；字段约束以 [ALIYUN::DFS::FileSystem 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82) 和 [ALIYUN::DFS::AccessRule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessrule#concept-41e995d) 为准。

## 核心选型与操作入口

- **创建或规划文件系统**：需要新的 HDFS 命名空间、容量、存储介质、冗余或吞吐时，使用 `ALIYUN::DFS::FileSystem`。容量、介质、冗余、吞吐和复用决策见 [创建文件系统与容量吞吐规划](knowledge://clouds/aliyun/products/dfs/create-file-system.md)。
- **授权网段访问**：已经具备文件系统和权限组，需要为 IP 地址或网段授予读写权限时，使用 `ALIYUN::DFS::AccessRule`。权限组来源、优先级和默认权限组风险见 [配置网段访问授权](knowledge://clouds/aliyun/products/dfs/authorize-network-access.md)。
- **完整可访问性不止于这两类资源**：计算节点需要通过挂载点访问文件系统，并在 Hadoop 客户端 `core-site.xml` 中配置挂载点域名；仅创建文件系统和访问规则不代表访问链路已经完成。挂载点、权限组创建等 ROS 资源不在已核实范围内，同栈创建前先核对官方 ROS 资源目录与 `GetResourceType` schema。
- **复用已有资源**：已有文件系统满足存储需求且只需调整授权时，不重复声明 `ALIYUN::DFS::FileSystem`；已有权限组满足管理要求时，将权限组 ID 作为 `AccessGroupId` 输入，只新增或调整 `ALIYUN::DFS::AccessRule`。需要同栈创建配套资源时，先核实资源类型、必填属性和绑定关系，不得从 API 或 SDK 参数名推断 ROS 属性。
- **字段冲突或摘要截断**：以官方 ROS 资源定义和产品指南为准；未核实内容不得写成完整枚举、校验白名单或全局限制。

## 相关导航

- ROS 模板通用写法、条件部署与输出：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- ROS 参数规范与参数元数据：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 官方资料

- [文件存储HDFS版产品概述](https://help.aliyun.com/zh/hdfs/what-is)
- [文件存储HDFS版基本概念](https://help.aliyun.com/zh/hdfs/basic-concepts)
- [文件存储HDFS版快速入门](https://help.aliyun.com/zh/hdfs/quick-start-1)
- [管理权限组](https://help.aliyun.com/zh/hdfs/user-guide/manage-permission-groups)
- [产品使用限制与性能指标](https://help.aliyun.com/zh/hdfs/restrictions-on-use)
- [ALIYUN::DFS::FileSystem 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-filesystem#concept-42ccc82)
- [ALIYUN::DFS::AccessRule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dfs-accessrule#concept-41e995d)
