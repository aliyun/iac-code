# 开通 PolarDB for AI

返回主入口：[云原生数据库 PolarDB](knowledge://clouds/aliyun/products/polardb/polardb.md)。

## 何时采用

需要在已有或同栈新建的 PolarDB 集群上开通 PolarDB for AI 功能时，使用 `ALIYUN::POLARDB::AITask`。该资源在集群上启用 AI 能力并关联节点类型，不创建集群、账号或网络。字段与条件必填项的完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-aitask)。

## 依赖与必填项

属性位于资源 `Properties` 下：

- `DBClusterId`（必填）：目标集群 ID；同栈创建时引用集群资源，复用已有集群时 `Ref` 集群 ID 参数，不重复创建集群（见[新建或复用集群](knowledge://clouds/aliyun/products/polardb/cluster-create-or-reuse.md)）。
- `Username`、`Password`（必填）：用于开通 PolarDB for AI 功能的数据库账号与口令，开通前该账号应已就绪。同栈创建账号时，让本资源与 `Account` 使用同一用户名参数并用 `DependsOn` 依赖账号资源，避免账号未创建先开通（账号写法见[账号、数据库与授权](knowledge://clouds/aliyun/products/polardb/accounts-and-databases.md)）。口令通过 `NoEcho: true` 的参数传入，不写入 `Outputs`。
- `NodeType`（可选）：节点类型。官方文档列出 `DLNode`（AI 节点，默认）与 `SearchNode`（搜索 AI 节点）；需要搜索 AI 节点时显式写 `SearchNode`，不依赖默认值；完整取值以官方资源定义为准。
- 其他部署模式的条件必选项以对应官方资源定义为准，摘录未覆盖的不要臆测，必要时经 ROS `GetResourceType` 核对。

返回属性（`Fn::GetAtt`）：`DBClusterId`，可用于确认开通目标集群。

最短局部片段（占位符示意，非完整模板）：

```json
"<AI任务逻辑ID>": {
  "Type": "ALIYUN::POLARDB::AITask",
  "Properties": {
    "DBClusterId": { "Ref": "<集群ID参数>" },
    "Username": { "Ref": "<账号参数>" },
    "Password": { "Ref": "<口令参数>" }
  }
}
```

## 边界与排查

- 开通 AI 功能与创建普通数据库账号（`ALIYUN::POLARDB::Account`）是不同资源，按需求选择。
- 开通 AI 功能不改变集群的白名单与访问链路；连接排查仍按产品入口的访问链路进行。
- 开通失败先核对：集群 ID 是否有效、账号是否已创建且口令正确、节点类型取值是否在官方定义内。
- 账号是否满足开通条件、引擎/版本与地域对 AI 功能的支持范围由官方产品文档与部署环境确认，本页不宣称已验证。
