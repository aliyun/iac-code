# 在已有实例上配置资源组

本专题覆盖 `ALIYUN::GPDB::DBResourceGroup` 的字段约束、参数传递和易错边界；产品用途与核心选型见主入口[云原生数据仓库 AnalyticDB PostgreSQL 版（GPDB）](knowledge://clouds/aliyun/products/gpdb/gpdb.md)。

## 何时采用

AnalyticDB 具备离线处理与在线分析的资源隔离能力（见[产品概述](https://help.aliyun.com/zh/analyticdb/)）。同一实例上有多类业务、需要按 CPU、内存、并发等维度约束各业务的计算资源占用时，用 `ALIYUN::GPDB::DBResourceGroup` 在已有实例上创建资源组；只做账号与数据库初始化、没有隔离诉求时不必声明该资源。资源组不创建实例，也不替代账号与数据库的初始化，后者见[在已有实例上初始化账号与数据库](knowledge://clouds/aliyun/products/gpdb/account-database-init.md)。

## 依赖与前提

- 实例必须已存在：`DBInstanceId` 必填并指向已有实例，取值由调用方参数或同栈实例资源的返回值提供，可调用 `DescribeDBInstances` 查询（官方资源文档注明）。
- 三个属性全部必填：`DBInstanceId`（string）、`ResourceGroupName`（string）、`ResourceGroupConfig`（map，即 JSON 对象），均直接位于 `Resources.<逻辑ID>.Properties` 下。
- 与账号/数据库在同一实例上配置时引用同一实例 ID；在官方摘要覆盖的属性范围内，资源组与 `ALIYUN::GPDB::Account`/`ALIYUN::GPDB::Database` 之间没有属性引用关系，不形成隐式依赖，仅共同依赖同一实例；需要控制先后顺序时用 `DependsOn` 显式声明。
- 官方摘要注明「其他部署模式的条件必选项请依据对应资源定义核对」：不同部署模式可能存在额外条件必填项，实例版本、存储模式等适用范围限制官方摘要未覆盖。涉及这些差异时先查 ROS `GetResourceType` 元数据或[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup)，无法确认时如实说明未确认状态，不写入推断值。

## 配置判断

- `ResourceGroupConfig` 是 `Properties` 下的配置对象，不是字符串也不是列表项，内部字段位于 `Properties.ResourceGroupConfig.<字段>`，不在 `Properties` 顶层；不得凭字段名或 API/SDK 参数名推断 ROS 层级。官方资源文档列出 `CpuRateLimit`、`MemoryLimit`、`MemorySharedQuota`、`MemorySpillRatio`、`Concurrency` 五个数值字段；各字段的单位、上下限与相互关系以官方资源定义为准。
- 文档中的取值示例如 `{"CpuRateLimit":10,"MemoryLimit":12,"MemorySharedQuota":20,"MemorySpillRatio":75,"Concurrency":3}` 只是常见示例，不是完整字段枚举或校验白名单，也不是推荐配额；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup)。
- 整体传参时对应参数 `Type` 为 `Json`，在属性处整体 `Ref` 该参数；不要把 JSON 序列化成字符串后经 String 参数传入，那会与该属性的 map 类型不符。
- `ResourceGroupName` 的命名 AllowedPattern 与长度约束官方摘要未给出；有命名疑问时查官方文档确认，不要套用 `ALIYUN::GPDB::Account` 的账号名规则（如小写字母开头、禁用 `gp` 前缀）。
- 官方摘要未列出该资源的可选属性；不要为「补齐字段」写入未核实的属性名或取值。调用方明确要求的配置即使与服务默认一致，也应显式落到对应属性。

最短局部片段（占位符示意，非完整模板；`<配置参数>` 为 `Type: Json` 的参数）：

```json
"<资源组逻辑ID>": {
  "Type": "ALIYUN::GPDB::DBResourceGroup",
  "Properties": {
    "DBInstanceId": {"Ref": "<实例ID参数>"},
    "ResourceGroupConfig": {"Ref": "<配置参数>"},
    "ResourceGroupName": {"Ref": "<资源组名参数>"}
  }
}
```

## 返回值与易错边界

- 可引用的 `Fn::GetAtt` 输出仅 `ResourceGroupConfig`、`ResourceGroupName`，**不含** `DBInstanceId`：它是必填输入，但不能作为该资源的 `Fn::GetAtt` 目标；不要按 Account/Database 的输出列表类推。需要向下游传递实例 ID 时，引用实例参数或实例资源本身。
- 资源组配置能否按预期生效属于云端运行结果，本页只支撑模板编写与离线核对，不承诺库存、权限、部署或运行时健康；实际生效情况以 ROS 堆栈事件与实例侧查询为准。
