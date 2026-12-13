# 查询集群节点

`DATASOURCE::EHPC::Nodes` 只读查询指定 E-HPC 集群的节点，不创建节点。字段完整定义见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377)。

## 何时采用

- 需要节点 ID 清单或节点详情（供后续资源引用、模板输出或按角色筛选排查问题）时声明本数据源。
- 新建集群并查询其节点：同栈声明 `ALIYUN::EHPC::Cluster` 与本数据源，见[创建 E-HPC 集群](knowledge://clouds/aliyun/products/ehpc/create-cluster.md)。
- 只查询已有集群：仅声明本数据源，集群 ID 由调用方传入，不要为此声明集群资源，避免误创建。

## 依赖与写法

必填 `ClusterId`（string），必须指向真实集群。以下均为数据源 `Properties` 顶层字段，不是嵌套配置对象。

- 查询同栈创建的集群（最短局部片段，非完整模板；`<...>` 占位符替换为实际逻辑 ID）：

  ```json
  "ClusterId": {"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}
  ```

  引用集群资源的输出属性即建立隐式依赖，ROS 保证先创建集群再查询节点，无需额外 `DependsOn`。
- 查询已有集群：`"ClusterId": {"Ref": "<集群ID参数名>"}`，由调用方经 String 参数传入。

## 过滤与刷新

- `Role` 节点类型：`Manager` 管控节点、`Login` 登录节点、`Compute` 计算节点。
- `HostName` 节点名模糊查询，支持 MySQL 正则；`HostNamePrefix`/`HostNameSuffix` 按主机名前缀/后缀过滤；`PrivateIpAddress` 按节点私网 IP 过滤。
- `RefreshOptions` 为栈更新时数据源的刷新策略，AllowedValues `Always`/`Never`。希望栈更新时保持上次查询结果选 `Never`（集群节点变化后数据源结果不会随之更新）；需要随栈更新重新查询节点选 `Always`（完整说明摘要截断，以官方 schema 为准）。
- 过滤条件会改变查询结果集；不需要过滤时只写 `ClusterId`。

## 输出与易错边界

- `Fn::GetAtt` 可取 `NodeIds`（节点 ID 列表）、`Nodes`（节点详情列表）。列表项内部字段未在离线摘要给出，引用具体子字段前查官方 schema 或文档，不得凭 API/SDK 返回参数推断 ROS 层级。
- 数据源只读，不产生节点；`ClusterId` 必须指向真实集群（同模板集群资源的输出，或调用方提供的已有集群 ID）。
