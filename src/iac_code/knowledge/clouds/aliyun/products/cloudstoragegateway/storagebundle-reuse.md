# 查询与复用网关集群

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。网关须归属某个网关集群（StorageBundle）。本页覆盖按业务场景划分集群、复用查询、同栈新建与列表盘点的选型、字段约束，以及与 Gateway 的依赖关系。

## 复用已有、同栈新建与列表查询

- **复用已有集群**：用单数数据源 `DATASOURCE::CloudStorageGateway::StorageBundle`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)），只读、不创建资源；调用方提供已知集群 ID，查询结果经输出属性暴露。集群是否真实存在只能在部署时确认，查不到会导致部署期查询失败，离线校验无法发现。
- **同栈新建集群**：用创建资源 `ALIYUN::CloudStorageGateway::StorageBundle`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)），会创建云资源；字段见下文，不得把数据源的必填输入 `StorageBundleId` 套用到创建资源。
- **筛选集群列表**：用 `DATASOURCE::CloudStorageGateway::StorageBundles`（[官方 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)），适合盘点已有集群或把结果交给后续编排；已知单个集群 ID 并需要其详情时用单数数据源。单数 `StorageBundleId` 与复数 `StorageBundleIds` 是不同属性，类型名末尾的 `s` 与输出清单须逐字对应，漏写或多写 `s` 都会导致引用错误。

## 按业务场景划分集群

官方产品架构说明：云上服务与部署在客户数据中心的网关实例可以形成存储网关集群，文件数据经该集群在云上与线下之间自由流动，典型场景为文件备份、数据分发、容灾，以及向多个物理机房快速发布数据（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)）。先按「是否需要经同一集群流动数据」划分集群，再按「有无可复用集群」决定复用或新建：

| 业务场景 | 集群划分 | 编排写法 |
| --- | --- | --- |
| 文件备份、数据分发、容灾、多机房快速发布等需要云上与线下（或多站点）网关间数据流动 | 参与同一数据流动的所有网关共用同一集群 | 有承载该业务的已有集群则全部接入同一集群（单数数据源查询或直供 ID）；否则同栈只新建一个 StorageBundle，各 Gateway 均引用其 `StorageBundleId` 输出 |
| 业务彼此独立、无跨网关数据流动需求，或需独立管理集群生命周期 | 各业务分别建集群或分别复用各自集群，避免无关业务耦合进同一数据流动域 | 每个集群一个创建资源，各自网关引用对应集群的输出 |

- 多台网关共享同栈新建集群：只声明一个 `ALIYUN::CloudStorageGateway::StorageBundle`，每台 Gateway 的 `Properties.StorageBundleId` 都写 `{"Fn::GetAtt": ["<集群资源逻辑ID>", "StorageBundleId"]}`，形成先建集群、后建各网关的隐式依赖；供其他栈复用时可在 `Outputs` 输出同一 `Fn::GetAtt` 表达式，后续栈以参数直供或单数数据源查询接入同一集群。
- 集群内数据流动由 CSG 产品服务实现，StorageBundle/Gateway 资源没有同步或复制类配置属性；数据流动的具体开启方式查官方使用场景与控制台文档，不臆造 ROS 属性。

部署前须核实的约束（官方摘录未确认，只给查证入口，不臆断取值或云端结果）：

- 混合部署位置：云上与线下实例可组成集群，但 `Location` 为 `Cloud` 与 `On_Premise` 的网关加入同一集群的具体条件、线下网关绑定云上集群的方式未从 ROS 摘录确认，查 [Gateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway) 与 CSG 控制台/线下网关文档。
- 跨地域能否共用同一集群：未确认；结合 Gateway 的 `ResourceRegionId` 语义查官方 schema 与 CSG 地域说明，不臆断可行或不可行。创建资源无地域/网络属性，集群实际归属地域及线下实例接入方式以控制台/API 文档为准。
- 同一集群可加入的网关数量上限、文件网关与块网关能否加入同一集群：未确认，查产品规格与使用限制文档（入口见[产品文档首页](https://help.aliyun.com/zh/csg/)）。

## Gateway 侧条件必填与数据源恒必填

两处同名属性规则不同，须区分：

- `ALIYUN::CloudStorageGateway::Gateway` 的 `Properties.StorageBundleId` 在 [Gateway schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway) 中标记可选，实为**条件必填**：未指定 `Properties.ResourceRegionId` 时必须指定。复核时逐项检查两个字段至少提供其一；JSON 可解析不代表满足该约束。
- `DATASOURCE::CloudStorageGateway::StorageBundle` 的 `Properties.StorageBundleId` **恒必填**（string），由调用方提供已知集群 ID，没有豁免条件。

集群 ID 的具体写法（两种供给方式）：

- 调用方直供：`"StorageBundleId": {"Ref": "<集群ID参数>"}`，无查询步骤，ID 正确性由调用方保证；被 `Ref` 引用的参数须在 `Parameters` 中声明。
- 同栈查询后引用：`"StorageBundleId": {"Fn::GetAtt": ["<数据源逻辑ID>", "StorageBundleId"]}`，形成先查询、后创建的隐式依赖，集群信息可同时用于 `Outputs` 或其他资源。

## 单数数据源：输入、刷新策略与输出

- `Properties.StorageBundleId`（string，恒必填）：要查询的已有集群 ID。
- `Properties.RefreshOptions`（string，可选）：栈更新时数据源的刷新策略，AllowedValues `Always`、`Never`（逐字一致），默认 `Never`。[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundle)确认：`Never` 更新栈时从不刷新数据源，`Always` 更新栈时始终刷新数据源；需要查询结果随栈更新刷新时选 `Always`，未要求时不主动补写。
- 输出属性（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`。官方文档注明 `CreateTime` 为秒（s）级时间戳；其余输出类型未给出，需要时查官方 schema，不得猜测。
- `StorageBundleId` 既是必填输入也是输出属性：输入写在 `Properties`，输出经 `Fn::GetAtt` 读取，层级不同，输出同名不代表可省略输入。输出属性不属于 `Properties`，不能写进输入，可用于 `Outputs` 或其他资源属性，属性名必须来自官方输出清单；`Ref` 与 `Fn::GetAtt` 合法目标的通用规则见[模板核验与元数据查询](knowledge://clouds/aliyun/products/cloudstoragegateway/schema-verification.md)。

## 同栈新建集群的字段与编排

字段依据[官方创建资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-storagebundle)，均为 `Properties` 下顶层属性：

- `StorageBundleName`（string，必填）：集群名称，1–60 个字符，可含大小写英文字母、中文、数字、句点（.）、下划线（_）、短划线（-），须以大小写英文字母或中文开头。
- `Description`（string，可选）：0–128 个字符，与 Gateway 的 `Description` 上限 255 不同，长度约束不互通；未要求时不主动补写。
- 创建资源没有 `StorageBundleId` 输入属性，官方属性也不含网络（如 `VSwitchId`）或计费参数；最小创建仅需合规名称，不得从 Gateway 或数据源字段推断额外必填项。
- 输出（`Fn::GetAtt`）：`CreateTime`、`Description`、`StorageBundleId`、`StorageBundleName`，与单数数据源输出同名但类型前缀不同（`ALIYUN::` 与 `DATASOURCE::`），输入约束也不同，须按各自类型逐字核对。
- 新建编排：无可复用集群时先声明创建资源，Gateway 经 `Fn::GetAtt` 引用其 `StorageBundleId` 输出（单/多网关共享写法见上文「按业务场景划分集群」），形成先建集群、后建网关的隐式依赖；Gateway 侧配置见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。

## 集群列表查询的输入与输出

字段依据[官方列表数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudstoragegateway-storagebundles)：

- 官方属性仅 `Properties.RefreshOptions`（string，可选），无必填输入；其他过滤字段未被已核实来源覆盖，需要时先查官方 schema，不得从单数数据源或 API/SDK 参数推断。`RefreshOptions` 的完整取值清单未从官方页面核实（`Always`/`Never` 为常见示例），启用前查官方 schema 确认，不得直接照搬单数数据源枚举。
- 输出（`Fn::GetAtt`）：`StorageBundleIds`（集群 ID 列表，List）、`StorageBundles`（集群信息列表，List，元素含 `Description`、`StorageBundleId`、`CreateTime`、`StorageBundleName`；`CreateTime` 为秒级时间戳字符串）。
- `Gateway.Properties.StorageBundleId` 取单个集群 ID（string），不能整体接收 `StorageBundleIds` 列表；需要单个 ID 时改用单数数据源查询、由调用方参数直接提供，或按 ROS 官方文档确认的列表元素选择方式处理（元素结构未确认时先查官方 schema）。

## 依赖编排（最短局部片段，占位符）

`Resources` 节选，演示数据源声明；逻辑 ID、参数名为占位符：

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudStorageGateway::StorageBundle",
    "Properties": {"StorageBundleId": {"Ref": "<集群ID参数>"}}
  }
}
```

Gateway 侧引用数据源输出的写法见上文「集群 ID 的具体写法」，属性名必须来自官方输出清单；Gateway 的必填与配置决策见[网关部署与配置决策](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)。

## 查询/跳过场景的条件控制

- 按参数取值启用或跳过资源/输出：在 `Conditions` 中用 `Fn::Equals` 定义条件，第一操作数 `{"Ref": "<参数名>"}`，第二操作数为对应字面值；在资源或输出上写 `"Condition": "<条件名>"`。用户指定操作数顺序时按其要求逐项核对。
- 输出引用被条件化的资源（含数据源）时，为输出设置相同条件，避免条件不成立时引用未创建/未查询的资源。资源的 `Condition` 与 `Type`、`Properties` 同级；输出的 `Condition` 与 `Value` 同级；条件名与 `Conditions` 中的键逐字一致。
- 用户要求为每个取值定义条件时，逐一声明全部条件，包括未挂到任何资源或输出的条件，不得只声明被引用的条件。
- `Condition` 只决定资源是否创建、输出是否评估，不放宽必填性、枚举与范围约束，也不改变 `Properties` 层级；条件化不免除参数声明。

## 易错点

- 数据源不创建集群，不能用来「顺便建集群」；目标集群不存在时部署期查询失败。
- 备份/容灾等需跨网关数据流动的场景每站点各建集群，失去集群内数据流动能力；先按场景划分集群，再决定复用或新建。
- 漏写数据源必填输入 `StorageBundleId`，或误以为同名输出属性可替代输入；把 Gateway 的条件必填 `StorageBundleId` 当纯可选省略、又不写 `ResourceRegionId`。
- 创建资源与数据源同名不同类：创建资源输入仅 `StorageBundleName`（必填）与 `Description`（可选），没有 `StorageBundleId` 输入；两者输出同名但须按各自类型核对。
- 单数与复数数据源的类型名或输出混用；把列表输出整体传给 Gateway 的单值 `StorageBundleId`。
- 长度约束不互通：创建资源 `StorageBundleName` 1–60、`Description` 0–128；Gateway 的 `Description` 0–255。
- `Condition` 名称未在 `Conditions` 中声明，或输出漏挂相同条件；`RefreshOptions` 枚举拼写错误（单数数据源 `Always`/`Never` 逐字一致）。
