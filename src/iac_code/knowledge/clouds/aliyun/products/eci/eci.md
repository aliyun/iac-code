# 弹性容器实例 ECI（ROS 知识）

本页地址：`knowledge://clouds/aliyun/products/eci/eci.md`。面向阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`，JSON/YAML）中的弹性容器实例 ECI 镜像缓存能力，覆盖创建资源 `ALIYUN::ECI::ImageCache` 与查询数据源 `DATASOURCE::ECI::ImageCache` 的用途、属性、返回值、依赖与引用规则。字段依据离线提供的官方 ROS 资源文档与 GetResourceType 属性摘要核对（来源见文末）；其他 ECI 资源类型未在本页覆盖，使用前应查询官方资源目录或 GetResourceType 核实。本页仅支撑模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

导航：[资源关系与典型场景](#资源关系与典型场景) · [ALIYUN::ECI::ImageCache](#aliyuneciimagecache创建镜像缓存) · [DATASOURCE::ECI::ImageCache](#datasourceeciimagecache查询镜像缓存) · [引用与命名通用规则](#引用与命名通用规则) · [条件与参数](#条件与参数) · [校验与查询顺序](#校验与查询顺序) · [官方来源](#官方来源)。通用 ROS 模板写法（常用函数、Outputs、条件部署等）见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 资源关系与典型场景

- `ALIYUN::ECI::ImageCache`：创建镜像缓存，预热指定容器镜像；创建成功后以输出属性 `ImageCacheId` 标识。
- `DATASOURCE::ECI::ImageCache`：按 `ImageCacheId` 查询单个**已存在**的镜像缓存，只读、不创建缓存；`ImageCacheId` 必填，不能无 ID 自动枚举或发现缓存。返回名称、大小、进度、快照等详情属性。
- 依赖方向：数据源依赖已存在的镜像缓存；缓存可由本栈 `ALIYUN::ECI::ImageCache` 创建，或已在栈外/其他栈创建。同模板内先创建后查询时，用 `Fn::GetAtt` 引用缓存资源的 `ImageCacheId` 建立隐式依赖（查询在缓存创建之后执行）；依赖由引用建立，不依赖资源声明顺序。

场景一（同栈先预热再查询，并在 Outputs 引用标识）：先声明 `ALIYUN::ECI::ImageCache` 并补齐必填属性，再声明 `DATASOURCE::ECI::ImageCache` 查询该缓存，最后在 `Outputs` 中引用缓存标识。最短局部示例（尖括号为占位符，实际模板必须替换为合法标识；用户指定的逻辑 ID 逐字保留；仅为局部结构，不是完整模板）：

```json
{
  "Resources": {
    "<缓存逻辑ID>": {
      "Type": "ALIYUN::ECI::ImageCache",
      "Properties": {
        "Image": { "Ref": "<镜像列表Json参数>" },
        "ImageCacheName": { "Ref": "<缓存名称参数>" },
        "SecurityGroupId": { "Ref": "<安全组参数>" },
        "VSwitchId": { "Ref": "<交换机参数>" }
      }
    },
    "<查询逻辑ID>": {
      "Type": "DATASOURCE::ECI::ImageCache",
      "Properties": {
        "ImageCacheId": { "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<查询逻辑ID>", "ImageCacheId"] }
    }
  }
}
```

若无需查询详情，`Outputs` 也可直接用 `{ "Fn::GetAtt": ["<缓存逻辑ID>", "ImageCacheId"] }` 引用缓存资源自身的标识；如需数据源的其他已核实返回字段（如 `SnapshotId`），`Fn::GetAtt` 须指向数据源资源，不得对缓存资源取数据源字段。

场景二（查询栈外已有缓存）：缓存已在其他栈或已有资源中创建，`ImageCacheId` 由调用方通过 String 参数传入：

```json
{
  "ImageCacheId": { "Ref": "<String参数名>" }
}
```

## ALIYUN::ECI::ImageCache（创建镜像缓存）

必填属性（属性路径均位于该资源 `Properties` 下）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.Image` | list | 用于创建镜像缓存的容器镜像列表，最多 20 项（Length Max 20）；列表项内部结构未在离线摘要中给出，使用前查询官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 层级 |
| `Properties.ImageCacheName` | string | 镜像缓存名称 |
| `Properties.SecurityGroupId` | string | 安全组 ID |
| `Properties.VSwitchId` | string | 交换机 ID；最多 10 个 vSwitch ID，用英文逗号分隔（如 `vsw-*,vsw-*`），是逗号分隔字符串而非 JSON 列表 |

可选能力（仅在用户要求或条件需要时写入，不主动补齐默认值）：

| 属性路径 | 类型 | 启用条件与说明 |
| --- | --- | --- |
| `Properties.AcrRegistryInfo` | list | ACR 实例信息；列表项内部结构需查官方 schema |
| `Properties.AutoMatchImageCache` | boolean | 是否启用镜像缓存层复用；完整匹配语义在离线摘要中被截断，使用前核对官方文档 |
| `Properties.EipInstanceId` | string | 拉取公网镜像时，需配置公网 IP（EIP）或为交换机配置 NAT 网关 |
| `Properties.ImageCacheSize` | integer | 缓存大小，单位 GiB；官方摘要标注默认值 20，除非用户要求不主动写入 |
| `Properties.ImageRegistryCredential` | list | 镜像仓库凭证，最多 10 项（Length Max 10）；私有仓库拉取需要凭证时使用；列表项内部结构需查官方 schema |
| `Properties.ResourceGroupId` | string | 资源组 ID |
| `Properties.RetentionDays` | integer | 保留天数，到期后镜像缓存过期并被删除；未设置时的默认策略在离线摘要中不完整，使用前核对官方文档 |
| `Properties.ZoneId` | string | 镜像缓存所在可用区 ID |

返回值（`Fn::GetAtt` 合法属性）：离线摘要仅确认 `ImageCacheId`。`SnapshotId`、`FlashSnapshotId` 等是数据源的返回字段（见下节），不是本资源的已确认返回值，不得混用。`Ref` 对该资源的返回值以官方文档为准。

## DATASOURCE::ECI::ImageCache（查询镜像缓存）

属性（属性路径均位于该数据源 `Properties` 下）：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.ImageCacheId` | string | 必填 | 要查询的镜像缓存 ID，目标缓存必须已存在 |
| `Properties.RefreshOptions` | string | 可选 | 资源栈更新时数据源的刷新策略，AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新数据源，`Always` 的完整语义在离线摘要中被截断，使用前以官方文档核实 |

返回值（`Fn::GetAtt` 合法属性，共 14 个）：`ContainerGroupId`、`CreateTime`、`EliminationStrategy`、`Events`、`ExpireDateTime`、`FlashSnapshotId`、`ImageCacheId`、`ImageCacheName`、`ImageCacheSize`、`ImageCacheTags`、`Images`、`Progress`、`ResourceGroupId`、`SnapshotId`。

易错差异：

- `SnapshotId` 与 `FlashSnapshotId` 是两个不同返回字段，按用户要求选取，不得混用或互相替代。
- 本页字段仅适用于单数查询类型 `DATASOURCE::ECI::ImageCache`（按 ID 查单个缓存）；复数列表类数据源（如 `DATASOURCE::ECI::ImageCaches`）未在本页核实，使用前查询官方 schema，不得套用本页属性与返回值清单。

## 引用与命名通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页占位符仅示意结构，不构成改名依据。
- `Ref` 的合法目标：已声明的资源逻辑 ID、已声明的参数名、支持的 ROS 伪参数（具体清单以官方 ROS 文档为准）。
- `Fn::GetAtt` 形如 `["<资源逻辑ID>", "<属性名>"]`：第一个元素只能是已声明的资源，不能把参数或伪参数作为被取属性的资源；第二个元素必须是该资源类型官方返回值清单中的合法属性。两个运算符的合法目标集合不同，不得合并为同一组规则。
- 列表等复杂结构属性（如 `Image`）可经 `Type: Json` 的参数用 `Ref` 整体传入，参数值须符合官方 schema 的列表结构；含敏感信息的参数可按用户要求设置 `NoEcho: true`。
- 属性填写范围：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `ImageCacheSize` 的 20）；用户明确选择的模式、版本或规格，即使等于服务默认值也应显式写入对应属性；可选能力可按上文启用条件介绍并按需启用。
- 改动边界：修改既有模板时，保留用户指定的命名与未授权改动的资源及内容；资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 真实资源 ID（如 `SecurityGroupId`、`VSwitchId`、已有缓存的 `ImageCacheId`）由调用方或用户提供，不得虚构。

## 条件与参数

- 条件用 `Fn::Equals` 定义，如 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<字面值>"]}`；资源与 Outputs 通过 `"Condition": "<条件名>"` 挂接，条件名按用户指定逐字保留。
- 引用带条件资源的输出应挂接相同条件，避免条件不成立时引用未创建的资源。
- 由调用方提供的参数不设置 `Default`，参数必填性即由此表达；ROS 参数定义不含 `Required` 字段，不得写入；`AllowedValues` 的取值与顺序按用户指定填写。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不自行添加。

## 校验与查询顺序

1. 先用本页与随任务提供的离线官方知识定位资源类型、必填属性、枚举、依赖与返回字段；属性名、类型、枚举、范围与返回字段以官方 ROS 资源文档核实为准（见[官方来源](#官方来源)），不得凭 API/SDK 参数名推断 ROS 层级。
2. 本页未覆盖的字段、被截断的说明或版本差异，查询目标官方 schema（如通过 `aliyun_api_doc` 调用 ROS/GetResourceType，或核对文末官方资源文档）；仍无法确认时在交付中明确说明，不引入未经核实的参数默认值或部署效果承诺。
3. 遇到临时性失败（如 GetResourceType 元数据暂不可用、文档搜索或抓取的 DNS 解析失败）：短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，不得据此判定 API 不受支持。网络搜索不可用时不反复重试，改用离线知识继续，标注未确认字段并说明应查询的官方目标。
4. 写入 `template.json` 后回读校验：JSON 可解析、结构合法；必填属性齐全；资源、参数、输出与用户要求逐项一致；用户指定的逻辑 ID、参数名与 `Ref` / `Fn::GetAtt` 表达式逐项核对且逐字一致，属性名属于对应资源的已核实返回值，引用目标均已声明；条件挂接正确。即使本页示例使用另一种有效写法，也按用户约束输出。此为离线校验，不代表部署或运行时验证。

## 官方来源

- `ALIYUN::ECI::ImageCache`：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache#concept-2325015>
- `DATASOURCE::ECI::ImageCache`：<https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache>

字段摘要依据离线提供的官方 ROS 资源目录与 GetResourceType 属性摘要整理；来源 URL 仅记录出处，不要求网络访问。摘要中被截断的描述（`AutoMatchImageCache` 启用条件、`RetentionDays` 默认策略、`RefreshOptions` 完整语义）与缺失的列表项内部结构，使用前应按上文查询顺序核对官方文档。