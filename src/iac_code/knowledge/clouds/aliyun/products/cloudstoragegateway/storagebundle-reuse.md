# 查询与复用网关集群

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页覆盖数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`（查询已有网关集群）的选型与引用决策，并说明同栈新建集群与集群列表查询的字段约束。单数数据源字段依据[官方数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)。

## 复用已有、同栈新建与列表查询

- 复用已有集群：用单数数据源，只读、不创建资源；调用方提供已知集群 ID，查询结果经输出属性暴露。集群是否真实存在只能在部署时确认。
- 同栈新建集群：用创建资源 [ALIYUN::CloudStorageGateway::StorageBundle](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)，会创建云资源；字段见下节，不得把数据源的必填输入 `StorageBundleId` 套用到创建资源。
- 筛选集群列表：用 [DATASOURCE::CloudStorageGateway::StorageBundles](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)，适合盘点已有集群或把结果交给后续编排；已知单个集群 ID 并需要其详情时用单数数据源。单数 `StorageBundleId` 与复数 `StorageBundleIds` 是不同属性，类型名末尾的 `s` 与输出清单须逐字对应，漏写或多写 `s` 都会导致引用错误。

## 单数数据源：输入与刷新策略

- `Properties.StorageBundleId`（string，恒必填）：要查询的已有集群 ID，由调用方提供。
- `Properties.RefreshOptions`（string，可选）：栈更新时数据源的刷新策略，AllowedValues `Always`、`Never`（逐字一致）。`Never` 表示栈更新时不刷新数据源（描述截断），`Always` 的完整语义摘要未给出，启用前查官方文档；未要求时不主动补写。

## 单数数据源：输出与引用层级

- 输出属性（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`；输出类型摘要未给出，不得猜测，需要时查官方 schema。
- `StorageBundleId` 既是必填输入也是输出属性：输入写在 `Properties`，输出经 `Fn::GetAtt` 读取，层级不同，输出同名不代表可省略输入。输出属性不属于 `Properties`，可用于 `Outputs` 或其他资源属性。
- `Fn::GetAtt` 只能以已声明资源（含数据源）为目标，属性名必须来自官方输出清单；`Ref` 的目标是已声明参数、资源或支持的伪参数。两个运算符的合法目标不同，不得混用。

## 同栈新建集群的字段与编排

字段依据[官方创建资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)，均为 `Properties` 下顶层属性：

- `StorageBundleName`（string，必填）：集群名称，1–60 个字符，可含大小写英文字母、中文、数字、句点（.）、下划线（_）、短划线（-），须以大小写英文字母或中文开头。
- `Description`（string，可选）：0–128 个字符，注意与 Gateway 的 `Description` 上限 255 不同，长度约束不互通；未要求时不主动补写。
- 创建资源没有 `StorageBundleId` 输入属性，官方属性也不含网络（如 `VSwitchId`）或计费参数；最小创建仅需合规名称，不得从 Gateway 或数据源字段推断额外必填项。
- 输出（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`，与单数数据源输出同名但类型前缀不同（`ALIYUN::` 与 `DATASOURCE::`），输入约束也不同，须按各自类型逐字核对。
- 新建编排：无可复用集群时先声明创建资源，再让 Gateway 的 `StorageBundleId` 经 `{"Fn::GetAtt": ["<集群资源逻辑ID>", "StorageBundleId"]}` 引用其输出，形成先建集群、后建网关的隐式依赖；Gateway 侧配置见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。

## 集群列表查询的输入与输出

字段依据[官方列表数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)：

- 官方属性仅 `Properties.RefreshOptions`（string，可选），无必填输入；其他过滤字段未被本轮来源覆盖，需要时先查官方 schema，不得从单数数据源或 API/SDK 参数推断。`RefreshOptions` 的完整取值清单本轮未从官方页面核实（旧稿摘要为 `Always`/`Never`），启用前查官方 schema 确认，不得直接照搬单数数据源枚举。
- 输出（`Fn::GetAtt`）：`StorageBundleIds`（集群 ID 列表，List）、`StorageBundles`（集群信息列表，List，元素含 `Description`、`StorageBundleId`、`CreateTime`、`StorageBundleName`；`CreateTime` 为秒级时间戳字符串）。
- `Gateway.Properties.StorageBundleId` 取单个集群 ID（string），不能整体接收 `StorageBundleIds` 列表；需要单个 ID 时改用单数数据源查询、由调用方参数直接提供，或按 ROS 官方文档确认的列表元素选择方式处理（元素结构未确认时先查官方 schema）。

## 与 Gateway 的依赖编排

典型编排：先声明数据源查询已有集群，再让 Gateway 的 `StorageBundleId` 引用其输出，形成先查询后创建的隐式依赖。最短 `Resources` 片段（占位符）：

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudStorageGateway::StorageBundle",
    "Properties": {
      "StorageBundleId": {"Ref": "<集群ID参数>"}
    }
  }
}
```

Gateway 侧引用表达式：`{"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}`；Gateway 的必填与配置决策见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。集群 ID 也可由调用方参数经 `Ref` 直接提供，无需数据源。

## 查询/跳过场景的条件控制

- 按参数取值启用或跳过资源/输出：在 `Conditions` 中用 `Fn::Equals` 定义条件，第一操作数 `{"Ref": "<参数名>"}`，第二操作数为对应字面值；在资源或输出上写 `"Condition": "<条件名>"`。用户指定操作数顺序时按其要求逐项核对。
- 输出引用被条件化的资源时，为输出设置相同条件，避免条件不成立时引用未创建的资源。资源的 `Condition` 与 `Type`、`Properties` 同级；输出的 `Condition` 与 `Value` 同级；条件名与 `Conditions` 中的键逐字一致。
- 用户要求为每个取值定义条件时，逐一声明全部条件，包括未挂到任何资源或输出的条件，不得只声明被引用的条件。
- `Condition` 只决定资源是否创建、输出是否评估，不放宽必填性、枚举与范围约束，也不改变 `Properties` 层级；条件化不免除参数声明。

## 易错点

- 数据源不创建集群：目标集群不存在时部署期查询失败，离线校验无法发现。
- 漏写必填输入 `StorageBundleId`，或误以为同名输出属性可替代输入。
- 创建资源与数据源同名不同类：创建资源输入仅 `StorageBundleName`（必填）与 `Description`（可选），没有 `StorageBundleId` 输入；两者输出同名但须按各自类型核对。
- 单数与复数数据源的类型名或输出混用；把列表输出整体传给 Gateway 的单值 `StorageBundleId`。
- 长度约束不互通：创建资源 `StorageBundleName` 1–60、`Description` 0–128；Gateway 的 `Description` 0–255。
- `Condition` 名称未在 `Conditions` 中声明，或输出漏挂相同条件。
- `RefreshOptions` 枚举拼写错误（单数数据源 `Always`/`Never` 逐字一致）。
