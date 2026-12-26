-- Keeps the last two words of a paragraph together in print, so no
-- paragraph ends with a line that holds one word or half of one. Tables are left alone,
-- since a tied pair can overflow a narrow cell.
if not quarto.doc.is_format("latex") then return {} end

local function tie(el)
  local c = el.content
  if #c < 12 then return nil end
  for i = #c, #c - 6, -1 do
    if c[i].t == "Space" or c[i].t == "SoftBreak" then
      local a, b = c[i - 1], c[i + 1]
      if a and b and (a.t == "Str" or a.t == "Code") and (b.t == "Str" or b.t == "Code")
         and #pandoc.utils.stringify(a) + #pandoc.utils.stringify(b) < 40 then
        c[i] = pandoc.Str("\u{a0}")
        -- and don't let the last word break at a hyphen
        if b.t == "Str" and b.text:match("^[%a]+[%.,:;%?!]?$") then
          c[i + 1] = pandoc.RawInline("latex", "\\mbox{" .. b.text .. "}")
        end
        el.content = c
        return el
      end
      return nil
    end
  end
end

return {{
  traverse = "topdown",
  Table = function(t) return t, false end,
  Para = tie,
  Plain = tie,
}}
