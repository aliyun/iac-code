# 开通 PolarDB for AI（AITask）

返回 [PolarDB 主入口](knowledge://clouds/aliyun/products/polardb/polardb.md)。

## 何时采用

`ALIYUN::POLARDB::AITask` 在**既有集群**上开通 PolarDB for AI 功能（创建 AI 任务），不创建集群，也不用于新建数据库或账号。仅在用户明确要求开通 AI 功能时声明。最小场景是复用既有集群：集群 ID 由 String 参数传入 `DBClusterId`；同栈新建集群时用 `Fn::GetAtt` 取 `DBCluster` 的 `DBClusterId`，由属性引用形成隐式依赖。

## 属性

依据 [AITask 资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardb-aitask)：

- `DBClusterId`、`Username`、`Password` 必填且不可更新。`Username` 是用于开通 AI 功能的数据库账号，须已存在于目标集群；`Password` 用 `NoEcho: true` 的参数传入并遮蔽，不写明文，不出现在输出或描述中。
- `NodeType` 可选、不可更新：`DLNode`（AI 节点，默认值）、`SearchNode`（搜索 AI 节点）。不主动补齐该可选默认值；用户明确指定节点类型时，即使取值等于默认值 `DLNode` 也要显式写入，优先经参数引用。
- 其他部署模式的条件必填项本页未完整覆盖，使用前查官方资源页或 `GetResourceType` 元数据确认，不凭字段名或 API/SDK 参数推断字段或取值。易错：OpenAITask API 中 `Username`/`Password` 可选，而 ROS `AITask` 中必填——API 可选不等于 ROS 可选，属性集与必填性以 ROS 资源页为准。

## 前提条件与常见错误

依据 [OpenAITask 接口说明](https://help.aliyun.com/zh/polardb/api-polardb-2017-08-01-openaitask)：

- 目标集群须已具备 AI 节点；尚无 AI 节点时先通过 CreateAINodes 创建，可用 DescribeAIDBClusters 确认。找不到 AI 节点时返回 `InvalidAINode.NotFound`，应核对 AI 节点是否就绪，而不是原样重试。
- `SearchNode` 仅在集群已创建搜索类 AI 节点时可用，否则可能返回 `InvalidParameter.NodeType`。
- 免费试用每个集群只能开启一次；已使用过免费试用的集群再次调用可能返回 `OperationDenied.AiFreeDLProbation`，应改用购买 AI 节点的路径。
- `DLNode` 已激活的集群无需重复调用，重复开启可能返回 `OperationDenied.AiOpenDLNode`。

## 依赖排序

集群与数据库账号必须先存在（同栈创建或既有资源经参数传入）。账号名、口令经参数传递不会形成对同栈 `DBCluster`/`Account` 资源的隐式依赖：同栈创建时用属性引用或 `DependsOn` 显式排序；`Account` 没有 `Fn::GetAtt` 返回属性，账号名只能引用创建它时使用的同一参数或用户给定名称。

## 输出

唯一返回属性是 `DBClusterId`；不要为该资源臆造其他输出，需要输出账号名或节点类型时用 `Ref` 引用对应输入参数。最短片段（逻辑 ID 以用户指定为准）：

```json
{ "Fn::GetAtt": ["<AI任务逻辑ID>", "DBClusterId"] }
```

目标地域与引擎版本对 PolarDB for AI 的支持、AI 节点规格售卖、账号能否开通该功能以及开通结果由部署方在云端核对。
