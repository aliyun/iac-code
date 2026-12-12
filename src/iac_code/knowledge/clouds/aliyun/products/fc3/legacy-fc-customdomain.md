# 旧版自定义域名配置排查（FC 2.0）

返回主参考：[函数计算 FC（FC3）ROS 参考](knowledge://clouds/aliyun/products/fc3/fc3.md)。

## 何时采用与依赖

为旧版 `ALIYUN::FC::Service` 下的 `ALIYUN::FC::Function` 绑定自有域名、配置访问路由与 HTTPS 证书时，声明 `ALIYUN::FC::CustomDomain`（[类型定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-customdomain)）。它属 FC 2.0 服务层级体系：路由以 `ServiceName`+`FunctionName` 定位函数，而旧版函数必须从属服务（见[旧版服务、函数与版本](knowledge://clouds/aliyun/products/fc3/legacy-fc.md)）；FC3 函数没有服务层级，域名用 `ALIYUN::FC3::CustomDomain`，两套属性与输出不可互相套用（见[域名、版本发布与部署期调用](knowledge://clouds/aliyun/products/fc3/fc3-extensions.md)）。只查询账号已有域名列表时用 `DATASOURCE::FC::CustomDomains`，不要为查询声明本管理资源（见[自定义域名列表查询](knowledge://clouds/aliyun/products/fc3/datasource-fc-customdomains.md)）。

依赖与前置事实：路由指向的服务与函数须已存在（由参数 `Ref` 定位）或同栈先声明（用 `Fn::GetAtt` 取 `ServiceName`、`FunctionName`）；路由 `Qualifier` 引用别名时，别名须已存在或同栈创建（见[别名创建与灰度发布](knowledge://clouds/aliyun/products/fc3/legacy-fc-alias.md)）。域名解析、备案等接入状态与证书有效性属账号侧或外部事实，模板离线校验通过不能证明部署或访问必然成功。

## 部署或访问报错时的核对清单

场景：为旧版服务下的函数绑定 HTTPS 自定义域名，模板离线校验通过，部署或访问阶段报错。按症状逐项核对；以下必填、取值与允许更新结论均以官方类型页属性表为依据：

### 协议取值被拒

- `Protocol` 必填且允许更新，类型页取值为 `HTTP`、`HTTPS`。不要自造取值或大小写变体；类型页未列出组合值，需要同时支持 HTTP 与 HTTPS 时先核对官方类型页与 FC API 当前定义，不要把 FC3 的 `HTTP,HTTPS` 写法当作旧版可用值。

### 证书或私钥报错

- 配置 `CertConfig` 时，其中 `CertName`、`PrivateKey`、`Certificate` 均必填；类型页要求 `PrivateKey` 与 `Certificate` 用 `\n` 转义换行符、把整个值写成一行。直接把多行 PEM 文本原样粘贴进模板会出错，先转为单行转义形式再写入或经参数传入。

### 更新域名或路由别名被拒

- `DomainName` 必填且不允许更新；`RouteConfig.Routes` 内 `Qualifier`（可选，别名）同样标注不允许更新。变更前不得假设可以原地更新；类型页未展开变更时的栈行为，实际结果（报错、替换或需重建）需以更新计划与栈事件核实后再执行。

### 路由报缺字段或路径不生效

- `RouteConfig` 可选，配置时其内 `Routes` 列表必填，每个路由项必填 `Path`（请求路径，如 `/login/*`）、`FunctionName` 与 `ServiceName`。缺 `ServiceName` 的 FC3 风格路由是常见错误来源；同时核对路径拼写与函数实际处理路径。

## 引用与易错边界

- 其余输入：`ApiVersion`（可选，允许更新）指定 API 版本；`Protocol`、`RouteConfig`、`CertConfig` 均允许更新。未展开的子结构与可运行 YAML/JSON 示例见官方类型页，不要把 FC3 模板改字段名后充当旧版模板。
- `Fn::GetAtt` 输出：`DomainName`（域名）、`Domain`（协议和域名）。引用单个域名用本资源输出；需要账号域名列表用数据源的 `DomainNames`/`CustomDomains`，两套输出不可混用。
- 漏读属性表时容易做出的错误决策：多行 PEM 直贴模板、原地修改域名或路由别名、按 FC3 习惯填路由缺 `ServiceName`；逐项对照上述清单修正后再部署。
- 配置核对无误仍失败时，在目标账号核实域名解析、备案、证书与所指向服务、函数状态；瞬时错误与配置错误的区分见主参考“关键操作判断”，不要反复改模板猜测。
