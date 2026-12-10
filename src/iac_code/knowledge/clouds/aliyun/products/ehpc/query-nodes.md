# 查询 E-HPC 集群节点

[返回 E-HPC ROS 入口](knowledge://clouds/aliyun/products/ehpc/ehpc.md)

`DATASOURCE::EHPC::Nodes` 只读查询指定集群的节点，适合在模板中取得节点 ID 或节点详情；它不创建、扩缩或修改节点。字段定义见 [`DATASOURCE::EHPC::Nodes` 官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ehpc-nodes#concept-a5e8377)。

## 先确定集群来源

`ClusterId` 是必填的 `String` 属性：

- 查询同栈创建的集群时，使用 `ALIYUN::EHPC::Cluster` 的 `ClusterId` 输出。`Fn::GetAtt` 引用同时建立隐式依赖，ROS 先创建集群再执行查询，无需只为排序添加 `DependsOn`。
- 查询已有集群时，`ClusterId` 可引用调用方提供的 `String` 参数，无需声明 `ALIYUN::EHPC::Cluster`。官方文档还指出可通过 `ListClusters` 获取集群 ID。

不要传入集群名称，也不要为了查询已有集群而新建集群。过滤和输出字段都位于该数据源，不能代替用户管理或节点创建资源。

## 按需缩小查询范围

以下过滤条件均位于数据源的 `Properties` 顶层：

- `Role` 按节点角色过滤，取值为 `Manager`（管控）、`Login`（登录）、`Compute`（计算）。
- `HostName` 按主机名模糊查询；随附离线 schema 说明支持 MySQL 正则，不应按 shell glob 语义理解。`HostNamePrefix`、`HostNameSuffix` 分别按主机名前缀、后缀过滤。
- `PrivateIpAddress` 按节点私网 IP 过滤；它只用于定位节点，不证明网络连通性。

只需全量节点时可省略过滤器。复杂正则和多个过滤条件的组合语义未在摘录中展开，使用前应查当前定义，不自行推断交集或优先级。

离线 `GetResourceType` 摘要另列出 `RefreshOptions`，取值为 `Always`、`Never`：前者在栈更新时刷新数据源，后者不刷新。后续栈更新需要重新读取节点时选 `Always`；接受沿用既有查询结果时才选 `Never`。当前网页未列出该属性时，应先核实目标环境 schema 和资源版本，不要强行写入。

## 选择输出并识别边界

通过 `Fn::GetAtt` 可获取：

- `NodeIds`：节点 ID 列表，适合只需要标识符的输出或后续引用。
- `Nodes`：节点详情列表。引用列表项内部字段前，应在当前官方文档或目标 schema 中确认字段名与层级，不从其他 API 的响应猜测。

`NodeIds` 与 `Nodes` 都是列表，但元素含义不同；不要把 `Nodes` 当作 ID 字符串列表，也不要把节点 ID 当作 `ClusterId`。查询结果为空与查询失败不是同一结论，应回查集群 ID、角色、主机名、IP 和刷新条件；未返回某个节点也不等于该节点在集群中不存在。

数据源不是持续监控机制，栈更新时不刷新所得结果不能当作实时节点清单。查询结果只代表该次求值及所设过滤条件下的结果，不构成对节点健康、作业可调度或集群权限的验证。
